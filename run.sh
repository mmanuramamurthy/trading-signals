#!/bin/bash
set -e
cd "$(dirname "$0")"

# Create .env from example if missing
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env — fill in your Angel One credentials or set DEMO_MODE=true"
fi

# Create venv with Python 3.11 if it doesn't exist
if [ ! -d .venv ]; then
    echo "Setting up Python 3.11 virtual environment..."
    /opt/homebrew/bin/python3.11 -m venv .venv
    .venv/bin/pip install -q -r requirements.txt
    echo "Dependencies installed."
fi

echo "Starting Trading Signal Dashboard at http://localhost:8501"
.venv/bin/streamlit run app.py --server.port 8501 --theme.base dark
