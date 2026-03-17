#!/bin/bash
# Quick launcher for Video Poker Arcade Kiosk
# Linux/Mac shell script

echo "========================================"
echo "Video Poker Arcade Kiosk"
echo "========================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3.8 or higher"
    exit 1
fi

# Check if dependencies are installed
echo "Checking dependencies..."
python3 -c "import pygame" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Installing dependencies..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "ERROR: Failed to install dependencies"
        exit 1
    fi
fi

echo ""
echo "Starting game..."
echo ""
python3 main.py

if [ $? -ne 0 ]; then
    echo ""
    echo "ERROR: Game exited with an error"
    read -p "Press Enter to exit..."
fi
