# State & Data Flow (Vision-to-Cart)

This document tracks the step-by-step technical workflow from execution to completion.

## 1. Initialization & Auth
1. User executes `npm start "<path-to-image>"`.
2. Agent checks for existing OAuth tokens.
3. If missing, triggers Dynamic Client Registration (DCR) and opens a browser for OTP authentication.
4. Initializes two MCP `HTTPTransport` clients (`foodClient`, `imClient`).

## 2. Address Context Locking
1. Agent calls `get_addresses` via `foodClient`.
2. Uses regex `/(.*?)\(ID:\s*([a-z0-9]+)\)/gi` to parse saved addresses.
3. Renders `@inquirer/prompts` CLI menu for the user to select an address.
4. Locks in `addressId` state.

## 3. Vision Processing
1. Image is converted to base64.
2. Prompts `gemini-2.5-flash` to extract items and quantities.
3. Returns JSON array: `[{ "item": "Toor Dal", "quantity": "2 Kg" }]`.

## 4. Orchestration Loop
*For each extracted item:*
1. Agent calls `search_products` via `imClient` passing `query` and `addressId`.
2. Agent deterministically strips `Data:\n` from the response and parses JSON.
3. Filters for `inStock === true` and `isAvail === true`.
4. Extracts top 10 cheapest `spinId` variants.
5. Displays interactive CLI menu.
6. User selects variant -> Agent calls `update_cart` with `spinId` and `addressId`.

### 4.1 Cart Insertion Caveats
- Every cart update invocation via `imClient` must include the `Accept: application/json, text/event-stream` header in the underlying stateless transport instance to avoid dropping payloads.
- Always map selection values strictly to `spinId` fields extracted from the `search_products` raw payload.

### 4.3 Swiggy Guardrails & Capping
- Instamart applies a maximum per-item variation cap (typically 5 items).
- The orchestration loop must actively clamp any extracted integer quantities exceeding this value to prevent a gateway `Max Per Item Quantity Limit Breached` crash.

## 5. Finalization
1. Loop completes.
2. Agent calls `get_cart` via `imClient` passing `addressId`.
3. Prints final formatted shopping summary.
4. Exits safely.
