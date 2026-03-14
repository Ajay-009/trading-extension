# F&O Prediction Tool

A professional-grade Futures and Options (F&O) prediction and execution tool. This system bridges real-time broker data (Groww), quantitative mathematical models (ATR/QuantLib), and AI reasoning (Google Gemini/LiteLLM) securely within a local environment.

## Architecture
The system consists of two primary parts:
1. **Python Backend**: Acts as the Brain. It fetches data, runs quantitative analysis (Delta, Technical Confluence), queries the AI model, symbolically verifies targets to prevent hallucinations, and routes orders via OpenAlgo.
2. **Chrome Extension UI**: Acts as the interface. It injects into the Groww web platform, scrapes current ticker DOM elements, displays the AI analysis securely via a side panel, and provides "Auto Execute" order triggers.

---

## 🚀 Setup Instructions

### 1. Backend Configuration
**Step 1.1**: Initialize the Python environment.
Ensure you have Python 3.9+ installed.

```bash
# Navigate to the backend directory
cd backend

# Create a virtual environment
python3 -m venv venv

# Activate the virtual environment
# On Mac/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install the required numerical and AI libraries
pip install -r requirements.txt
```

**Step 1.2**: Set up environment variables.
Copy the `.env.example` file to create your active `.env` file.

```bash
cp .env.example .env
```
Open the `.env` file and input your Active API Keys:
- `GROWW_API_KEY`: Required for live trading data.
- `GROWW_API_SECRET`: Required for historical analysis endpoint.
- `GEMINI_API_KEY`: Required for the AI Brain reasoning layer.

### 2. Chrome Extension Configuration
**Step 2.1**: Install the unpacked extension into your browser.
1. Open Google Chrome (or Chromium-based browser like Brave/Edge).
2. Navigate to the extensions page: `chrome://extensions/`
3. Enable **Developer mode** (toggle in the top right corner).
4. Click **Load unpacked** in the top left.
5. Select the `extension/` folder located inside this project repository.

### 3. Running the Application
The `start.sh` automation script will check your environment variables, initialize the Python backend, and launch the Flask server on port 8000.

**To run the system:**
```bash
# From the root "new project" directory:
chmod +x start.sh
./start.sh
```

**Using the UI:**
Once the backend API is live (port 8000) and the OpenAlgo bridge is running (port 5000):
1. Navigate to the Groww platform in your browser where the extension is installed.
2. Open a specific Options contract page.
3. Click the **F&O Assistant** extension icon to open the Side Panel.
4. Click **Analyze with AI** to view verified trading targets and automated execution buttons.
