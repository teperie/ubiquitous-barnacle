#!/bin/bash

echo "===================================="
echo "Upbit Trading Bot"
echo "===================================="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies if needed
echo "Checking dependencies..."
pip install -r requirements.txt --quiet

# Create data directories
mkdir -p data/logs

echo ""
echo "Starting server..."
echo "Server will run on http://localhost:8000"
echo "API Docs: http://localhost:8000/docs"
echo ""

python main.py
