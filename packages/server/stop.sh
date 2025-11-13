#!/bin/bash

echo "===================================="
echo "Stopping Upbit Trading Bot Server"
echo "===================================="
echo ""

echo "Finding processes on port 8000..."
PID=$(lsof -ti:8000)

if [ -z "$PID" ]; then
    echo "No server running on port 8000"
else
    echo "Killing process ID: $PID"
    kill -9 $PID
    echo "Server stopped!"
fi

echo ""
