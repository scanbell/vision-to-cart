To get the full breakdown of the 35 tools across the three Swiggy MCP servers, you can query the `/tools` endpoint on any of them to get the current schema.

Below are the key sub-endpoints/methods available for each domain, based on the Swiggy Builders Club standard:

---

### **1. Food (`/food`)**

*Focus: Restaurant discovery and food delivery.*

* `get_addresses`: Retrieves the user's saved delivery locations.
* `search_restaurants`: Searches for restaurants based on query, lat/long, or address.
* `get_menu`: Fetches the full menu for a specific `restaurantId`.
* `add_to_cart`: Adds specific menu items (including variants and customizations) to the cart.
* `get_cart`: Views current cart contents.
* `place_order`: Finalizes and places the food order.
* `track_order`: Provides real-time status of a delivery.

### **2. Instamart (`/im`)**

*Focus: Quick-commerce groceries.*

* `search_products`: Searches for items across 50k+ SKUs.
* `get_product_details`: Retrieves price, availability, and description for a SKU.
* `add_to_im_cart`: Adds grocery items to the Instamart cart.
* `get_im_cart`: Retrieves the Instamart cart state.
* `checkout_im`: Completes the grocery transaction.
* `get_im_order_history`: Fetches past items for "re-order" functionality.

### **3. Dineout (`/dineout`)**

*Focus: Table reservations.*

* `search_dineout_restaurants`: Finds restaurants offering table bookings.
* `get_availability`: Checks specific time slots and table capacity.
* `create_booking`: Reserves a table at a chosen time and capacity.
* `get_booking_status`: Tracks your current reservation.
* `cancel_booking`: Manages booking cancellations.

---

### **Foundational Sub-endpoints (Shared)**

These are crucial for the "Agent" lifecycle and apply to all three servers:

* `tools/list`: Returns the complete schema of all available sub-endpoints (the "dictionary" of what the agent can do).
* `resources/list`: Lists data resources available to the agent (like saved addresses or profile metadata).
* `prompts/list`: Returns predefined prompts or task-templates that the agent can use to initiate common workflows (e.g., "reorder my usual").

### **How to see these yourself**

Since you now have a working connection with your `HTTPTransport` fix, you don't need to guess the names of these sub-endpoints. You can ask your agent to list everything it can do by making this exact call:

```typescript
const tools = await client.callTool({ 
  name: "tools/list", 
  arguments: {} 
});
console.log(tools);

```

This will return the exact, live schema from Swiggy’s server, showing you every parameter and field required for every sub-endpoint. Would you like me to generate a script that automatically iterates through these to print a clean "Help Menu" for your agent?