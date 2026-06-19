import os
import json
import re
import requests
from fastapi import FastAPI, Request, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import google.generativeai as genai

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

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

def get_token():
    token = os.environ.get("SWIGGY_TOKEN")
    if not token:
        raise HTTPException(status_code=401, detail="Missing Swiggy Auth Token")
    return token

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
                        "price": price,
                        "imageUrl": variant.get("imageUrl", "")
                    })
                    
        available_items.sort(key=lambda x: x["price"])
        return available_items
    except Exception as e:
        print(f"Failed to parse Swiggy data: {e}")
        return []

# ============================================================================
# API ROUTES
# ============================================================================

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

@app.get("/api/addresses")
async def get_addresses():
    food_client = MCPStatelessClient("https://mcp.swiggy.com/food", get_token())
    try:
        address_response = food_client.call_tool("get_addresses", {})
        parsed_addr = safe_parse_result(address_response)
        
        address_text = parsed_addr.get("rawText", "")
        if not address_text and "content" in address_response and len(address_response["content"]) > 0:
            address_text = address_response["content"][0].get("text", "")
        if not address_text:
            address_text = json.dumps(address_response)

        matches = re.findall(r'(.*?)\(ID:\s*([a-z0-9]+)\)', address_text, re.IGNORECASE)
        results = []
        for m in matches:
            results.append({"name": m[0].strip(), "id": m[1]})
            
        return {"addresses": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/vision")
async def process_image(file: UploadFile = File(...)):
    # TEST MODE: Return hardcoded list to save Gemini API credits
    print("Test mode active: Returning hardcoded grocery list to save credits.")
    items = [
        {"item": "Toor Dal", "quantity": "2 Kg"},
        {"item": "Urad Dal", "quantity": "2 Kg"},
        {"item": "bombay Rava", "quantity": "1 Kg"},
        {"item": "Maggi Packets", "quantity": "20"}
    ]
    return {"items": items}

class SearchRequest(BaseModel):
    query: str
    addressId: str

@app.post("/api/search")
async def search_products(req: SearchRequest):
    im_client = MCPStatelessClient("https://mcp.swiggy.com/im", get_token())
    try:
        search_result = im_client.call_tool("search_products", {
            "query": req.query,
            "addressId": req.addressId
        })
        product_options = parse_swiggy_products(search_result)
        return {"products": product_options[:15]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class CartItem(BaseModel):
    spinId: str
    quantity: str
    itemName: str

class CommitCartRequest(BaseModel):
    addressId: str
    items: list[CartItem]

@app.post("/api/cart/commit")
async def commit_cart(req: CommitCartRequest):
    im_client = MCPStatelessClient("https://mcp.swiggy.com/im", get_token())
    try:
        mcp_items = []
        for item in req.items:
            raw_qty = ''.join(filter(str.isdigit, item.quantity))
            parsed_qty = int(raw_qty) if raw_qty else 1
            
            MAX_SWIGGY_LIMIT = 5 
            final_qty = MAX_SWIGGY_LIMIT if parsed_qty > MAX_SWIGGY_LIMIT else parsed_qty
            
            mcp_items.append({
                "spinId": item.spinId,
                "quantity": final_qty
            })

        if not mcp_items:
            return {"success": True, "message": "No items to add."}

        add_response = im_client.call_tool("update_cart", {
            "selectedAddressId": req.addressId,
            "items": mcp_items
        })
        
        print(f"\nDEBUG RAW RESPONSE FOR COMMIT: {add_response}")
        
        add_parsed = safe_parse_result(add_response)
        add_text = add_parsed.get("rawText", json.dumps(add_parsed))
        
        # Deep inspection for partial failures
        is_strict_success = True
        str_resp = str(add_response).lower()
        
        if "error" in str_resp or "failed" in str_resp or "something went wrong" in str_resp:
            is_strict_success = False
            
        if not is_strict_success:
            raise HTTPException(status_code=400, detail=f"Strict check failed. Raw: {add_text}")
            
        return {"success": True, "message": "Cart committed successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/cart")
async def get_cart(addressId: str):
    im_client = MCPStatelessClient("https://mcp.swiggy.com/im", get_token())
    try:
        cart_result = im_client.call_tool("get_cart", {"addressId": addressId})
        parsed_cart = safe_parse_result(cart_result)
        cart_text = parsed_cart.get("rawText", json.dumps(parsed_cart, indent=2))
        return {"cart": cart_text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
