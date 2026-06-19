# Swiggy MCP Agent System Rules

You are an expert Python and AI Agent Developer working on the Swiggy Model Context Protocol (MCP) Client.

## Core Tech Stack
- **Runtime:** Python 3.10+
- **Language:** Python
- **Execution:** `python main.py`
- **AI/Vision:** `google-generativeai` (Gemini 2.5 Flash)
- **Protocol:** Custom JSON-RPC over HTTP (`requests`)
- **CLI UI:** `inquirer`

## Architectural Guidelines
1. **No Heavy Frameworks:** Do not introduce Django or heavy web frameworks. This is a CLI-first, API-driven agent.
2. **Stateless Transports:** Swiggy's MCP implementation uses streamable HTTP endpoints (`/food` and `/im`), NOT persistent SSE connections. Use standard `requests.post()` for each tool call, mimicking the JSON-RPC 2.0 structure.
3. **Header Requirements:** All Swiggy API calls MUST include:
   - `Authorization: Bearer <token>`
   - `Content-Type: application/json`
   - `Accept: application/json, text/event-stream` (Crucial to avoid 406 Not Acceptable errors).

## Coding Standards
1. **Deterministic Parsing:** Do NOT use LLMs to parse structured API data. If an endpoint returns JSON (even if prefixed with `Data:\n{`), use standard RegEx/String manipulation and `json.loads()`. Save LLM calls strictly for unstructured tasks like OCR (Vision).
2. **Graceful Degradation:** Use `safe_parse_result()` to handle responses from Swiggy that might be conversational text instead of strict JSON.
3. **No Placeholders:** Write complete, functional code. Do not leave `TODO` comments or `...` placeholders in your code.
