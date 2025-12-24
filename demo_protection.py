#!/usr/bin/env python3
"""
Teleporter Demo - Visual Test
Shows both protected and unprotected windows side-by-side for comparison
"""

import sys
from AppKit import (
    NSApplication, NSWindow, NSTextView, NSScrollView,
    NSMakeRect, NSColor, NSFont, NSFloatingWindowLevel,
    NSBorderlessWindowMask, NSBackingStoreBuffered,
    NSWindowSharingNone, NSWindowSharingReadOnly,
    NSApplicationActivationPolicyRegular
)
from Foundation import NSObject
from PyObjCTools import AppHelper
import objc


class DemoWindowController(NSObject):
    def init(self):
        self = objc.super(DemoWindowController, self).init()
        if self is None:
            return None
        
        self.create_protected_window()
        self.create_unprotected_window()
        
        return self
    
    def create_protected_window(self):
        """Create INVISIBLE window (protected from screen capture)"""
        frame = NSMakeRect(50, 300, 300, 200)
        
        self.protected_window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            frame,
            NSBorderlessWindowMask,
            NSBackingStoreBuffered,
            False
        )
        
        self.protected_window.setLevel_(NSFloatingWindowLevel)
        self.protected_window.setBackgroundColor_(
            NSColor.colorWithCalibratedRed_green_blue_alpha_(0.0, 0.2, 0.0, 0.95)
        )
        self.protected_window.setOpaque_(False)
        self.protected_window.setHasShadow_(True)
        
        # 🔒 THIS LINE MAKES IT INVISIBLE TO SCREEN SHARING!
        self.protected_window.setSharingType_(NSWindowSharingNone)
        
        # Add text
        text_frame = NSMakeRect(10, 10, 280, 180)
        text_view = NSTextView.alloc().initWithFrame_(text_frame)
        text_view.setFont_(NSFont.fontWithName_size_("Menlo", 14))
        text_view.setTextColor_(NSColor.whiteColor())
        text_view.setBackgroundColor_(NSColor.clearColor())
        text_view.setEditable_(False)
        text_view.setString_("""🔒 PROTECTED WINDOW

This window is INVISIBLE when:
• Screen sharing on Zoom/Teams
• Recording with QuickTime
• Using OBS/ScreenFlow
• Taking screenshots

You can see it, but screen
capture tools CANNOT!

It will appear as a BLACK BOX
in recordings and screen shares.

Perfect for:
✓ Interview notes
✓ Speaker notes  
✓ Private information
✓ Cheat sheets (use ethically!)""")
        
        self.protected_window.setContentView_(text_view)
        self.protected_window.makeKeyAndOrderFront_(None)
    
    def create_unprotected_window(self):
        """Create VISIBLE window (normal screen capture)"""
        frame = NSMakeRect(400, 300, 300, 200)
        
        self.unprotected_window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            frame,
            NSBorderlessWindowMask,
            NSBackingStoreBuffered,
            False
        )
        
        self.unprotected_window.setLevel_(NSFloatingWindowLevel)
        self.unprotected_window.setBackgroundColor_(
            NSColor.colorWithCalibratedRed_green_blue_alpha_(0.2, 0.0, 0.0, 0.95)
        )
        self.unprotected_window.setOpaque_(False)
        self.unprotected_window.setHasShadow_(True)
        
        # Normal window - VISIBLE to screen capture
        self.unprotected_window.setSharingType_(NSWindowSharingReadOnly)
        
        # Add text
        text_frame = NSMakeRect(10, 10, 280, 180)
        text_view = NSTextView.alloc().initWithFrame_(text_frame)
        text_view.setFont_(NSFont.fontWithName_size_("Menlo", 14))
        text_view.setTextColor_(NSColor.whiteColor())
        text_view.setBackgroundColor_(NSColor.clearColor())
        text_view.setEditable_(False)
        text_view.setString_("""🔓 NORMAL WINDOW

This window is VISIBLE when:
• Screen sharing on Zoom/Teams
• Recording with QuickTime
• Using OBS/ScreenFlow
• Taking screenshots

Everyone can see this window
in your screen shares and
recordings.

This is how regular apps work.

Compare with the GREEN window
on the left - that one is
invisible to screen capture!""")
        
        self.unprotected_window.setContentView_(text_view)
        self.unprotected_window.makeKeyAndOrderFront_(None)


class DemoApp:
    def __init__(self):
        self.app = NSApplication.sharedApplication()
        self.app.setActivationPolicy_(NSApplicationActivationPolicyRegular)
        self.controller = DemoWindowController.alloc().init()
    
    def run(self):
        print("=" * 70)
        print("🎬 TELEPORTER DEMO - Screen Capture Protection Test")
        print("=" * 70)
        print()
        print("TWO WINDOWS ARE NOW VISIBLE:")
        print()
        print("  🟢 GREEN WINDOW (LEFT)  = 🔒 PROTECTED - Invisible to screen sharing")
        print("  🔴 RED WINDOW (RIGHT)   = 🔓 NORMAL - Visible to screen sharing")
        print()
        print("=" * 70)
        print()
        print("HOW TO TEST:")
        print()
        print("1. Open QuickTime Player")
        print("2. File → New Screen Recording")
        print("3. Click the record button")
        print("4. Look at both windows on your screen")
        print()
        print("RESULTS:")
        print("  • The GREEN window will appear as a BLACK BOX")
        print("  • The RED window will be fully visible")
        print()
        print("5. Stop recording and play it back")
        print("6. Verify: GREEN = black box, RED = visible")
        print()
        print("=" * 70)
        print()
        print("ALTERNATIVE TEST:")
        print("  - Start Zoom/Teams meeting")
        print("  - Share your screen")
        print("  - View from another device")
        print("  - GREEN window = black box")
        print("  - RED window = fully visible")
        print()
        print("=" * 70)
        print()
        print("Press Cmd+Q to quit this demo")
        print()
        
        AppHelper.runEventLoop()


if __name__ == '__main__':
    try:
        demo = DemoApp()
        demo.run()
    except KeyboardInterrupt:
        print("\n\n👋 Demo stopped!")
        sys.exit(0)
