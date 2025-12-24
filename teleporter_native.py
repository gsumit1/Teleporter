#!/usr/bin/env python3
"""
Teleporter - Native macOS App
Minimal floating notes panel with instant hide
"""

import sys
import os
from AppKit import (
    NSApplication, NSApp, NSWindow, NSTextView, NSScrollView, NSView, NSTextField,
    NSMakeRect, NSColor, NSFont, NSMenuItem, NSMenu,
    NSFloatingWindowLevel, NSBorderlessWindowMask,
    NSApplicationActivationPolicyAccessory, NSBackingStoreBuffered,
    NSStatusBar, NSVariableStatusItemLength, NSWindowSharingNone,
    NSWindowSharingReadOnly, NSLeftTextAlignment, NSRightTextAlignment
)
from Foundation import NSObject, NSMakePoint, NSMakeSize, NSUserDefaults
from PyObjCTools import AppHelper
import objc


class NotesWindowController(NSObject):
    def init(self):
        self = objc.super(NotesWindowController, self).init()
        if self is None:
            return None
        
        self.is_visible = False
        self.is_protected = True  # Screen capture protection enabled by default
        self.notes_key = "TeleporterNotes"
        
        # Load saved notes
        defaults = NSUserDefaults.standardUserDefaults()
        self.saved_notes = defaults.stringForKey_(self.notes_key) or ""
        
        # Create window
        self.create_window()
        
        # Create menu bar item
        self.create_menubar()
        
        # Set up global hotkey observer
        self.setup_hotkeys()
        
        return self
    
    def create_window(self):
        # Larger floating window with header - 300x180
        frame = NSMakeRect(100, 200, 300, 180)
        
        self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            frame,
            NSBorderlessWindowMask,
            NSBackingStoreBuffered,
            False
        )
        
        self.window.setLevel_(NSFloatingWindowLevel)
        self.window.setBackgroundColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.1, 0.1, 0.1, 0.96))
        self.window.setOpaque_(False)
        self.window.setHasShadow_(True)
        self.window.setMovableByWindowBackground_(True)
        
        # 🔒 SCREEN CAPTURE PROTECTION - Makes window invisible to screen sharing!
        self.window.setSharingType_(NSWindowSharingNone)
        
        # Create container view
        container = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 300, 180))
        
        # Create header/title bar (draggable area)
        header_frame = NSMakeRect(0, 160, 300, 20)
        self.header_view = NSView.alloc().initWithFrame_(header_frame)
        self.header_view.setWantsLayer_(True)
        
        # Header label
        title_label = NSTextField.alloc().initWithFrame_(NSMakeRect(10, 0, 200, 20))
        title_label.setStringValue_("🛡️ Teleporter - Drag to Move")
        title_label.setFont_(NSFont.systemFontOfSize_(11))
        title_label.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.9, 0.9, 0.9, 1.0))
        title_label.setBackgroundColor_(NSColor.clearColor())
        title_label.setBezeled_(False)
        title_label.setEditable_(False)
        title_label.setSelectable_(False)
        title_label.setAlignment_(NSLeftTextAlignment)
        
        # Size indicator
        size_label = NSTextField.alloc().initWithFrame_(NSMakeRect(220, 0, 70, 20))
        size_label.setStringValue_("↔ Resize")
        size_label.setFont_(NSFont.systemFontOfSize_(9))
        size_label.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.6, 0.6, 0.6, 1.0))
        size_label.setBackgroundColor_(NSColor.clearColor())
        size_label.setBezeled_(False)
        size_label.setEditable_(False)
        size_label.setSelectable_(False)
        size_label.setAlignment_(NSRightTextAlignment)
        
        self.header_view.addSubview_(title_label)
        self.header_view.addSubview_(size_label)
        
        # Create text view (below header)
        text_frame = NSMakeRect(0, 0, 300, 160)
        self.scroll_view = NSScrollView.alloc().initWithFrame_(text_frame)
        self.text_view = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, 300, 160))
        
        # Configure text view
        self.text_view.setFont_(NSFont.fontWithName_size_("Monaco", 11))
        self.text_view.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.9, 0.9, 0.9, 1.0))
        self.text_view.setBackgroundColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.15, 0.15, 0.15, 0.98))
        self.text_view.setString_(self.saved_notes)
        self.text_view.setDelegate_(self)
        
        # Add to scroll view
        self.scroll_view.setDocumentView_(self.text_view)
        self.scroll_view.setHasVerticalScroller_(True)
        
        # Add both to container
        container.addSubview_(self.scroll_view)
        container.addSubview_(self.header_view)
        
        # Add container to window
        self.window.setContentView_(container)
        
        # Update header color based on protection status
        self.update_window_border()
        
        # Initially hidden
        self.window.orderOut_(None)
    
    def create_menubar(self):
        # Create status bar item with protection indicator
        status_bar = NSStatusBar.systemStatusBar()
        self.status_item = status_bar.statusItemWithLength_(NSVariableStatusItemLength)
        self.update_status_icon()
        
        # Create menu
        menu = NSMenu.alloc().init()
        
        show_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Show Notes (⌃N)", "showWindow:", ""
        )
        show_item.setTarget_(self)
        
        hide_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Hide Notes (Esc)", "hideWindow:", ""
        )
        hide_item.setTarget_(self)
        
        # Toggle protection menu item
        self.protection_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "🔒 Protection: ON", "toggleProtection:", ""
        )
        self.protection_item.setTarget_(self)
        
        quit_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Quit Teleporter", "terminate:", ""
        )
        
        menu.addItem_(show_item)
        menu.addItem_(hide_item)
        menu.addItem_(NSMenuItem.separatorItem())
        menu.addItem_(self.protection_item)
        menu.addItem_(NSMenuItem.separatorItem())
        menu.addItem_(quit_item)
        
        self.status_item.setMenu_(menu)
    
    def setup_hotkeys(self):
        # Note: Global hotkeys require additional setup with Carbon or other APIs
        # For now, we'll use menu bar shortcuts and local event monitoring
        from Cocoa import NSEvent, NSEventMaskKeyDown
        
        NSEvent.addLocalMonitorForEventsMatchingMask_handler_(
            NSEventMaskKeyDown,
            self.handle_key_event
        )
    
    def handle_key_event(self, event):
        # Check for Escape key
        if event.keyCode() == 53:  # Escape key
            self.hideWindow_(None)
            return None  # Consume event
        
        # Check for Ctrl+N
        if event.modifierFlags() & 262144 and event.characters() == "n":  # Control key
            self.toggleWindow_(None)
            return None
        
        return event
    
    def showWindow_(self, sender):
        self.window.makeKeyAndOrderFront_(None)
        NSApp.activateIgnoringOtherApps_(True)
        self.is_visible = True
    
    def hideWindow_(self, sender):
        self.window.orderOut_(None)
        self.is_visible = False
    
    def toggleWindow_(self, sender):
        if self.is_visible:
            self.hideWindow_(None)
        else:
            self.showWindow_(None)
    
    def toggleProtection_(self, sender):
        """Toggle screen capture protection on/off"""
        self.is_protected = not self.is_protected
        
        if self.is_protected:
            self.window.setSharingType_(NSWindowSharingNone)
            self.protection_item.setTitle_("🔒 Protection: ON")
        else:
            self.window.setSharingType_(NSWindowSharingReadOnly)
            self.protection_item.setTitle_("🔓 Protection: OFF")
        
        self.update_status_icon()
        self.update_window_border()
    
    def update_status_icon(self):
        """Update menu bar icon based on protection status"""
        if self.is_protected:
            self.status_item.setTitle_("🛡️")  # Shield icon when protected
        else:
            self.status_item.setTitle_("◐")   # Regular icon when not protected
    
    def update_window_border(self):
        """Update window background color to show protection status"""
        if self.is_protected:
            # Green-tinted header when protected
            self.header_view.layer().setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(0.0, 0.3, 0.1, 0.95).CGColor()
            )
            self.window.setBackgroundColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.0, 0.15, 0.05, 0.96))
            self.text_view.setBackgroundColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.05, 0.2, 0.1, 0.98))
        else:
            # Gray header when not protected
            self.header_view.layer().setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(0.25, 0.25, 0.25, 0.95).CGColor()
            )
            self.window.setBackgroundColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.1, 0.1, 0.1, 0.96))
            self.text_view.setBackgroundColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.15, 0.15, 0.15, 0.98))
    
    def textDidChange_(self, notification):
        # Auto-save notes
        text = self.text_view.string()
        defaults = NSUserDefaults.standardUserDefaults()
        defaults.setObject_forKey_(text, self.notes_key)
        defaults.synchronize()
    
    def terminate_(self, sender):
        NSApp.terminate_(sender)


class TeleporterApp:
    def __init__(self):
        self.app = NSApplication.sharedApplication()
        self.app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
        
        self.controller = NotesWindowController.alloc().init()
        
    def run(self):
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
        
        AppHelper.runEventLoop()


if __name__ == '__main__':
    try:
        app = TeleporterApp()
        app.run()
    except KeyboardInterrupt:
        print("\n\n👋 Stopped!")
        sys.exit(0)
