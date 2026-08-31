#!/usr/bin/env python3
"""
CodePro - Coding Professional
Main entry point

Usage:
    python3 teleporter.py
    ./teleporter.py
"""

import sys
import os

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

try:
    # Corporate networks often run a TLS-inspecting proxy whose root CA is trusted
    # by macOS (System keychain/MDM) but not by Python's bundled cert stores, which
    # causes "CERTIFICATE_VERIFY_FAILED: self-signed certificate in certificate
    # chain". truststore makes Python validate HTTPS certs via the OS trust store.
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

from src.app import main

if __name__ == '__main__':
    main()
