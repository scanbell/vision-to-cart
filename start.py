import uvicorn
import os
import sys
from auth import authenticate

def main():
    print("\n--- Swiggy Vision-to-Cart Web Server Initializing ---")
    try:
        token = authenticate()
        os.environ["SWIGGY_TOKEN"] = token
        print("Successfully authenticated with Swiggy.")
        print("Starting FastAPI server...")
        uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False)
    except Exception as e:
        print(f"\nFailed to start server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
