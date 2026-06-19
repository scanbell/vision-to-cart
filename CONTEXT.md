# Project Context: Swiggy Vision-to-Cart Agent

## Overview
This project is an autonomous Command-Line Agent that utilizes Google's Gemini Vision model to read a handwritten grocery list from an image and automatically adds the cheapest available items to a user's Swiggy Instamart cart using the Swiggy Model Context Protocol (MCP).

## Directory Structure
```
.
├── main.py           # The main orchestration loop and CLI application
├── auth.py           # Handles Dynamic Client Registration and PKCE OAuth
├── .env              # Environment variables (GEMINI_API_KEY)
├── requirements.txt  # Dependencies
└── ...
```

## Key Architectural Concepts

### 1. Dual-Client Architecture
Swiggy separates Food delivery and Instamart grocery delivery into entirely separate MCP servers. 
- `/food`: Used for fetching `get_addresses`.
- `/im`: Used for `search_products`, `update_cart`, and `get_cart`.
The agent connects a custom stateless JSON-RPC client to each endpoint.

### 2. Location Context (Hyper-Local Constraint)
Instamart inventory is strictly dependent on the delivery address (Dark Store availability). Before searching for products, the agent MUST call `get_addresses` and prompt the user to lock in a specific `addressId`. This ID is required for all subsequent product and cart tool calls.

### 3. Tool Parsing
Swiggy MCP tools often return "Agentic" human-readable text wrapping the JSON payload (e.g., `Data:\n{...}`). The application uses deterministic string replacing to isolate the JSON and extract `spinId`s (Swiggy's internal variant ID, not `productId`).
