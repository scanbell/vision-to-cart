# Swiggy Vision-to-Cart 🛒✨

An intelligent, AI-powered web application that turns handwritten or typed grocery lists into a fully populated Swiggy Instamart cart in seconds.

Built with **FastAPI**, **Vanilla JS/CSS**, and powered by **Google Gemini 2.5 Flash** for blazing-fast OCR and the **Swiggy Model Context Protocol (MCP)** for seamless headless cart orchestration.

---

## 🌟 Features

- **Snap & Shop**: Upload a photo of a grocery list (English or regional languages like Telugu) and Gemini will digitize it into structured items.
- **Stateless MCP Integration**: Communicates directly with Swiggy Instamart's backend using secure, headless JSON-RPC HTTP calls.
- **Smart Aggregation**: Resolves variants locally and commits the final cart atomically, bypassing the Instamart anti-hoarding limits.
- **Glassmorphism UI**: A gorgeous, dark-themed Single Page Application (SPA) with smooth micro-animations.

---

## ⚙️ Prerequisites

1. **Python 3.10+**
2. **A valid Swiggy account** (for authentication)
3. **Google Gemini API Key** (for Vision OCR)

---

## 🚀 Setup & Installation

**1. Clone the repository**
```bash
git clone https://github.com/scanbell/vision-to-cart.git
cd vision-to-cart
```

**2. Set up a Virtual Environment (Recommended)**
```bash
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate
```

**3. Install Dependencies**
```bash
pip install -r requirements.txt
```

**4. Configure Environment Variables**
Create a `.env` file in the root directory and add your Gemini API Key:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```
*(Note: If you want to bypass the API to save credits, the server is currently configured with a hardcoded mock "Test Mode" fallback in `app.py`!)*

---

## 🏃‍♂️ How to Run the App

Instead of starting the Uvicorn server directly, use the provided launcher script. This ensures the Dynamic Client Registration (DCR) and PKCE OAuth flow securely refreshes your Swiggy session token before spinning up the web interface.

**Run the launcher:**
```bash
python start.py
```

**What happens next:**
1. A browser window will briefly open for you to verify your phone number with Swiggy via OTP.
2. Once authenticated, the terminal will indicate the FastAPI server has started.
3. Open your browser and navigate to: **[http://localhost:8000](http://localhost:8000)**

---

## 🛠️ Tech Stack

- **Backend**: FastAPI, Uvicorn, Python
- **Frontend**: HTML5, CSS3 (Vanilla), JavaScript
- **AI / OCR**: Google Generative AI (Gemini 2.5 Flash)
- **Protocol**: Model Context Protocol (MCP) via JSON-RPC

---

## 💡 Troubleshooting

- **Server Crash on Start**: Ensure your `requirements.txt` dependencies are fully installed.
- **Cart Not Updating**: If items aren't appearing in your cart, check the terminal running `start.py` for raw `DEBUG RAW RESPONSE` Swiggy error payloads (e.g., store stock limits).
- **Vision Failed**: Ensure `GEMINI_API_KEY` is properly loaded into the environment and your Google Cloud project has billing/quotas enabled.
