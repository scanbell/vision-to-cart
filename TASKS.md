# Feature Roadmap

This is the living checklist for the Swiggy MCP Agent.

## Active Debugging
- [x] Fix Instamart Cart insertion failures: Resolve `spinId` parameter payload mapping inside the `imClient.callTool("add_to_im_cart")` block.
- [ ] Implement robust logging for `safeParseResult()` on cart tool responses to capture raw error strings returned under Swiggy Report IDs.

## Completed
- [x] Initial PKCE OAuth flow and DCR integration.
- [x] Implement Gemini 2.5 Flash for image OCR.
- [x] Connect dual MCP clients for `/food` and `/im`.
- [x] Interactive address selection using `@inquirer/prompts`.
- [x] Deterministic parsing of Swiggy `search_products` raw data.
- [x] End-to-end cart orchestration.
- [x] Refactored orchestration loop to use `update_cart` and `get_cart` in Python client.
- [x] Fixed address locking payload matching mismatch.

## Up Next
- [ ] **Food Delivery Integration:** Extend the agent to parse restaurant menus and add cooked food to the `/food` cart.
- [x] **Cart Validation:** Implement safe-clamp checks to intercept item quantities before issuing `update_cart` calls.
- [ ] **Payment Intent:** Explore if Swiggy MCP exposes tools to trigger UPI checkout links to finalize the order.
- [ ] **Session Recovery:** Improve error handling to automatically refresh the OAuth token if a session expires mid-loop.
