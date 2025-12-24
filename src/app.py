"""
Main Application class for Teleporter
"""

import sys
from AppKit import NSApplication, NSApplicationActivationPolicyAccessory
from PyObjCTools import AppHelper

from .window_controller import NotesWindowController


class TeleporterApp:
    """Main Teleporter application"""
    
    def __init__(self):
        self.app = NSApplication.sharedApplication()
        self.app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
        
        self.controller = NotesWindowController.alloc().init()
    
    def run(self):
        """Start the application event loop"""
        self._print_startup_message()
        AppHelper.runEventLoop()
    
    def _print_startup_message(self):
        """Print startup information to console"""
        print("=" * 60)
        print("⚡ TELEPORTER - Screen-Share Invisible App")
        print("=" * 60)
        print("\n✅ App running in menu bar (🛡️)\n")
        print("CONTROLS:")
        print("  Click menu bar icon → Show/Hide")
        print("  Esc key → Hide window instantly")
        print("  ⌃N → Toggle window\n")
        print("FEATURES:")
        print("  🔒 SCREEN CAPTURE PROTECTION - Window is INVISIBLE when sharing!")
        print("  • Invisible to Zoom, Teams, Meet, Discord")
        print("  • Invisible to OBS, QuickTime, screen recorders")
        print("  • Native macOS floating window with drag handle")
        print("  • Always on top (when visible)")
        print("  • Draggable anywhere on screen")
        print("  • 300x180px resizable window")
        print("  • Auto-saves notes\n")
        print("PROTECTION STATUS:")
        print("  🛡️ Menu bar icon = Protection ON (invisible)")
        print("  ◐ Menu bar icon = Protection OFF (visible)")
        print("  Green tint = Protected")
        print("  Gray = Not protected\n")
        print("HOW TO MOVE:")
        print("  • Click and drag the window header bar")
        print("  • Header shows: '🛡️ Teleporter - Drag to Move'")
        print("  • Drag anywhere on the gray/green header\n")
        print("TIP: Keep protection ON during interviews/presentations!\n")
        print("-" * 60)
        print("\nPress Ctrl+C in terminal or 'Quit' from menu to stop\n")


def main():
    """Entry point for the application"""
    try:
        app = TeleporterApp()
        app.run()
    except KeyboardInterrupt:
        print("\n\n👋 Stopped!")
        sys.exit(0)
