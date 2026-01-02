#!/usr/bin/env python3
"""
PrepPro - Presentation & Preparation Professional
Main entry point

Usage:
    python3 teleporter.py
    ./teleporter.py
"""

import sys
import os

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.app import main

if __name__ == '__main__':
    main()
