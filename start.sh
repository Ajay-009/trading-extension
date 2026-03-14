#!/bin/bash

echo "==========================================="
echo " Starting F&O Prediction Tool Backend      "
echo "==========================================="

cd "$(dirname "$0")/backend" || exit 1

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "[!] Warning: .env file not found in backend/ directory."
    echo "[!] Please copy .env.example to .env and add your API keys."
    echo "[!] The app will run, but will use mock data for testing."
    echo ""
fi

# Check if venv exists
if [ ! -d "venv" ]; then
    echo "[*] Virtual environment not found. Setting up..."
    python3 -m venv venv
fi

echo "[*] Activating virtual environment..."
source venv/bin/activate

echo "[*] Ensuring dependencies are installed (this is fast if already cached)..."
pip install -r requirements.txt

echo "[*] Starting Flask backend server on port 8000..."
python server.py
