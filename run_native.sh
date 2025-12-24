#!/bin/bash

# Teleporter - Screen-Share Invisible App Launcher
echo "🚀 Starting Teleporter Native App..."
echo ""

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3."
    exit 1
fi

# Check if PyObjC is installed
if ! python3 -c "import AppKit" 2>/dev/null; then
    echo "📦 Installing dependencies..."
    pip3 install -r requirements.txt
    echo ""
fi

echo "=" 
echo "⚡ LAUNCHING SCREEN-SHARE INVISIBLE APP"
echo "="
echo ""
echo "Your notes window will be INVISIBLE to:"
echo "  ✓ Zoom, Teams, Google Meet, Discord"
echo "  ✓ OBS, QuickTime, ScreenFlow"
echo "  ✓ All screen recording software"
echo ""
echo "Look for the 🛡️ icon in your menu bar!"
echo ""

# Run the native app
python3 teleporter_native.py
