import sys
import os
import json
import re
import requests
import inquirer
import google.generativeai as genai
from dotenv import load_dotenv
from auth import authenticate

load_dotenv()

# ============================================================================
# SECTION 1: STATELESS JSON-RPC CLIENT (MCP)
# ============================================================================

class MCPStatelessClient:
    def __init__(self, url: str, token: str):
        self.url = url
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream"
        }
        self.msg_id = 1

    def call_tool(self, name: str, arguments: dict):
        payload = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": name,
                "arguments": arguments
            },
            "id": self.msg_id
        }
        self.msg_id += 1
        
        response = requests.post(self.url, headers=self.headers, json=payload)
        response.raise_for_status()
        data = response.json()
        
        if "error" in data:
            raise Exception(f"RPC Error: {data['error']}")
        
        return data.get("result", {})

# ============================================================================
# SECTION 2: UTILITY FUNCTIONS & PARSERS
# ============================================================================

def safe_parse_result(mcp_result: dict):
    if not mcp_result or "content" not in mcp_result or not isinstance(mcp_result["content"], list):
        return mcp_result
    
    if len(mcp_result["content"]) == 0:
        return mcp_result
        
    text = mcp_result["content"][0].get("text", "")
    if not text:
        return mcp_result
        
    try:
        return json.loads(text)
    except Exception:
        return {"rawText": text}

def parse_swiggy_products(mcp_result: dict):
    try:
        data_block = None
        for content in mcp_result.get("content", []):
            text = content.get("text", "")
            if text and text.strip().startswith("Data:\n{"):
                data_block = text
                break
                
        if not data_block:
            return []
            
        json_string = data_block.replace("Data:\n", "", 1)
        data = json.loads(json_string)
        
        available_items = []
        for product in data.get("products", []):
            if not product.get("inStock") or not product.get("isAvail"):
                continue
                
            for variant in product.get("variations", []):
                if variant.get("isInStockAndAvailable"):
                    brand = product.get('brand', '')
                    brand_prefix = f"{brand} " if brand else ""
                    name = f"{brand_prefix}{variant.get('displayName')} ({variant.get('quantityDescription')})"
                    
                    price_info = variant.get("price", {})
                    price = price_info.get("offerPrice") or price_info.get("mrp") or 0
                    
                    available_items.append({
                        "id": variant.get("spinId"),
                        "name": name,
                        "price": price
                    })
                    
        available_items.sort(key=lambda x: x["price"])
        return available_items
    except Exception as e:
        print(f"Failed to parse Swiggy data: {e}")
        return []

def extract_items_with_gemini(image_path: str, retries: int = 1) -> list:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        raise Exception("Please set a valid GEMINI_API_KEY in your .env file.")
        
    genai.configure(api_key=api_key)
    
    if not os.path.exists(image_path):
        raise Exception(f"Image not found at path: {image_path}")
        
    mime_type = "image/jpeg"
    if image_path.endswith(".png"):
        mime_type = "image/png"
    elif image_path.endswith(".webp"):
        mime_type = "image/webp"
        
    # Read the file
    with open(image_path, "rb") as f:
        image_data = f.read()

    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        generation_config={"response_mime_type": "application/json"}
    )
    
    prompt = """Perform OCR and translation on this image. It contains Telugu and English text representing a grocery list. 
Extract the items and output ONLY a structured JSON array of objects. 
Do not wrap it in markdown block quotes. The format MUST be exactly:
[ { "item": "string", "quantity": "string" } ]"""
    
    contents = [
        prompt,
        {"mime_type": mime_type, "data": image_data}
    ]

    try:
        print(f"Analyzing image: {image_path}...")
        response = model.generate_content(contents)
        text = response.text.strip()
        
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
            
        items = json.loads(text.strip())
        if not isinstance(items, list):
            raise Exception("Parsed result is not an array")
        return items
    except Exception as e:
        if retries > 0:
            print("Vision extraction failed, retrying...")
            return extract_items_with_gemini(image_path, retries - 1)
        raise Exception(f"Failed to extract items from image: {e}")

# ============================================================================
# SECTION 3: MAIN ORCHESTRATION LOOP
# ============================================================================

def main():
    args = sys.argv[1:]
    if not args:
        print("Usage: python main.py <path-to-image>")
        sys.exit(1)
        
    image_path = " ".join(args)

    try:
        print("\n--- Vision-to-Cart Agent Initializing ---")
        
        token = authenticate()
        print("Successfully authenticated with Swiggy.")

        im_client = MCPStatelessClient("https://mcp.swiggy.com/im", token)
        food_client = MCPStatelessClient("https://mcp.swiggy.com/food", token)

        print("\nFetching saved addresses to set location context...")
        address_response = food_client.call_tool("get_addresses", {})
        parsed_addr = safe_parse_result(address_response)
        
        address_text = parsed_addr.get("rawText")
        if not address_text and "content" in address_response and len(address_response["content"]) > 0:
            address_text = address_response["content"][0].get("text", "")
        if not address_text:
            address_text = json.dumps(address_response)

        matches = re.findall(r'(.*?)\(ID:\s*([a-z0-9]+)\)', address_text, re.IGNORECASE)
        selected_address_id = None

        if not matches:
            fallback_matches = re.findall(r'ID:\s*([a-z0-9]+)', address_text, re.IGNORECASE)
            if not fallback_matches:
                raise Exception("No saved addresses found. Please add an address on Swiggy first.")
            selected_address_id = fallback_matches[0]
            print(f"Using fallback Address ID Context: {selected_address_id}")
        else:
            choices = [
                (f"{m[0].strip()}", m[1]) for m in matches
            ]
            
            questions = [
                inquirer.List(
                    'address',
                    message="Select a delivery address context (Choose a highly serviceable one):",
                    choices=choices,
                )
            ]
            answers = inquirer.prompt(questions)
            if not answers:
                sys.exit(0)
            selected_address_id = answers['address']
            print(f"Using Address ID Context: {selected_address_id}")

        items_to_buy = [
            {"item": "Toor Dal", "quantity": "2 Kg"},
            {"item": "Urad Dal", "quantity": "2 Kg"},
            {"item": "bombay Rava", "quantity": "1 Kg"},
            {"item": "Maggi Packets", "quantity": "20"}
        ]
        print(f"\nUsing base list to save credits:")
        for item in items_to_buy:
            print(f" - {item['item']} ({item['quantity']})")

        print("\n--- Starting Instamart Orchestration ---")
        for product in items_to_buy:
            print(f"\n>> Processing: {product['item']} (Qty: {product['quantity']})")
            try:
                search_result = im_client.call_tool("search_products", {
                    "query": product['item'],
                    "addressId": selected_address_id
                })

                product_options = parse_swiggy_products(search_result)

                if not product_options:
                    print(f"No available items found for \"{product['item']}\". Skipping.")
                    continue
                
                product_options = product_options[:10]
                
                choices = [
                    (f"₹{p['price']} - {p['name']}", p['id']) for p in product_options
                ]
                choices.append(("⏭️  Skip this item", "SKIP"))

                questions = [
                    inquirer.List(
                        'product',
                        message=f"Select an option for \"{product['item']}\":",
                        choices=choices,
                    )
                ]
                answers = inquirer.prompt(questions)
                if not answers:
                    continue
                    
                selected_id = answers['product']

                if selected_id == "SKIP":
                    print(f"Skipped {product['item']}.")
                    continue

                selected_product = next((p for p in product_options if p['id'] == selected_id), None)
                final_product_name = selected_product['name'] if selected_product else 'Item'

                raw_qty = ''.join(filter(str.isdigit, product.get("quantity", "1")))
                parsed_qty = int(raw_qty) if raw_qty else 1
                
                MAX_SWIGGY_LIMIT = 5 
                if parsed_qty > MAX_SWIGGY_LIMIT:
                    print(f"⚠️ Capping quantity for {product['item']} to {MAX_SWIGGY_LIMIT} to prevent Swiggy Item Limit Breach.")
                    final_qty = MAX_SWIGGY_LIMIT
                else:
                    final_qty = parsed_qty

                add_response = im_client.call_tool("update_cart", {
                    "selectedAddressId": selected_address_id,
                    "items": [{
                        "spinId": selected_id,
                        "quantity": final_qty
                    }]
                })
                
                add_parsed = safe_parse_result(add_response)
                add_text = add_parsed.get("rawText", json.dumps(add_parsed))
                
                if "error" in add_text.lower() or "something went wrong" in add_text.lower():
                    print(f"Failed to add {final_product_name}. The store serving this address might be out of stock or unserviceable.")
                    print(f"Raw Error: {add_text}")
                else:
                    print(f"Successfully added {final_product_name} to your Swiggy cart.")

            except Exception as err:
                print(f"Failed to process \"{product['item']}\": {err}")

        print("\nFetching final Instamart Cart summary...")
        try:
            cart_result = im_client.call_tool("get_cart", {"addressId": selected_address_id})
            parsed_cart = safe_parse_result(cart_result)
            cart_text = parsed_cart.get("rawText", json.dumps(parsed_cart, indent=2))
            
            print("\n=== SHOPPING SUMMARY ===")
            print(cart_text)
            print("========================\n")
        except Exception as e:
            print(f"Failed to fetch cart: {e}")

        print("Workflow complete!")

    except Exception as error:
        print(f"\nAgent Workflow Error: {error}")
        sys.exit(1)

if __name__ == "__main__":
    main()
