import os
import json
import base64
import hashlib
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
import requests
from dotenv import load_dotenv

load_dotenv()

def generate_random_string(length=32):
    return secrets.token_urlsafe(length)[:length]

def generate_code_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode('ascii')).digest()
    return base64.urlsafe_b64encode(digest).decode('ascii').rstrip('=')

def authenticate():
    client_id = os.getenv("SWIGGY_CLIENT_ID")
    auth_url_base = os.getenv("SWIGGY_AUTH_URL", "https://mcp.swiggy.com/auth/authorize")
    token_url = os.getenv("SWIGGY_TOKEN_URL", "https://mcp.swiggy.com/auth/token")
    register_url = os.getenv("SWIGGY_REGISTER_URL", "https://mcp.swiggy.com/auth/register")
    port = int(os.getenv("PORT", "3000"))
    redirect_uri = f"http://localhost:{port}/callback"

    if not client_id or client_id == 'your_client_id_here':
        print("No static CLIENT_ID found. Initiating Dynamic Client Registration for prototyping phase...")
        try:
            reg_res = requests.post(
                register_url,
                json={
                    "redirect_uris": [redirect_uri],
                    "token_endpoint_auth_method": "none",
                    "grant_types": ["authorization_code"],
                    "response_types": ["code"]
                },
                headers={"Content-Type": "application/json"}
            )
            reg_res.raise_for_status()
            reg_data = reg_res.json()
            client_id = reg_data["client_id"]
            print("Dynamic Client Registration successful. Obtained ephemeral client_id.")
        except Exception as e:
            raise Exception(f"Failed to dynamically register client: {e}")

    if not client_id:
        raise Exception("Failed to obtain a CLIENT_ID.")

    state = generate_random_string(32)
    code_verifier = generate_random_string(64)
    code_challenge = generate_code_challenge(code_verifier)

    auth_code = None
    returned_state = None
    auth_error = None

    class CallbackHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass # Disable logging

        def do_GET(self):
            nonlocal auth_code, returned_state, auth_error
            query_components = parse_qs(urlparse(self.path).query)
            
            if 'error' in query_components:
                auth_error = query_components['error'][0]
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"<h1>Authentication Error</h1>")
                return

            if 'state' in query_components:
                returned_state = query_components['state'][0]
            
            if 'code' in query_components:
                auth_code = query_components['code'][0]
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                self.wfile.write(b"<h1>Authentication Successful!</h1><p>You can close this window and return to your terminal.</p>")
            else:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"<h1>Error</h1><p>No authorization code found.</p>")

    server = HTTPServer(('localhost', port), CallbackHandler)
    
    auth_url = f"{auth_url_base}?response_type=code&client_id={client_id}&redirect_uri={redirect_uri}&state={state}&code_challenge={code_challenge}&code_challenge_method=S256"
    
    print(f"Local callback server listening on http://localhost:{port}/callback")
    print("Opening browser for user sign-in via OTP...")
    webbrowser.open(auth_url)
    
    # Handle single request
    server.handle_request()
    server.server_close()

    if auth_error:
        raise Exception(f"Authentication error: {auth_error}")
    if returned_state != state:
        raise Exception("State mismatch in OAuth callback. Potential CSRF.")
    if not auth_code:
        raise Exception("No authorization code found.")

    # Exchange code for token
    try:
        token_res = requests.post(
            token_url,
            data={
                "grant_type": "authorization_code",
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "code": auth_code,
                "code_verifier": code_verifier
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        token_res.raise_for_status()
        token_data = token_res.json()
        
        if "access_token" not in token_data:
            raise Exception("No access_token returned from token endpoint.")
            
        return token_data["access_token"]
    except Exception as e:
        raise Exception(f"Failed to exchange code for token: {e}")
