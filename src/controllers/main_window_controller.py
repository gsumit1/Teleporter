"""
Main Window Controller
Manages the floating notes window with screen capture protection
"""

import logging
from AppKit import (
    NSApplication, NSApp, NSWindow, NSTextView, NSScrollView, NSView, NSTextField,
    NSMakeRect, NSMakeSize, NSColor, NSFont, NSMenuItem, NSMenu,
    NSFloatingWindowLevel, NSBorderlessWindowMask, NSBackingStoreBuffered,
    NSStatusBar, NSVariableStatusItemLength, NSWindowSharingNone,
    NSWindowSharingReadOnly, NSLeftTextAlignment, NSRightTextAlignment, NSEvent,
    NSEventMaskKeyDown
)
from Foundation import NSObject, NSUserDefaults
import objc

from ..constants import *
from ..views import ResizeHandleView
from .input_window_controller import InputWindowController
from .content_list_controller import ContentListController
from .teleprompter_controller import TeleprompterController

logger = logging.getLogger(__name__)


class MainWindowController(NSObject):
    """Controller for the floating notes window"""
    
    def init(self):
        self = objc.super(MainWindowController, self).init()
        if self is None:
            return None
        
        self.is_visible = False
        self.is_protected = True  # Screen capture protection enabled by default
        
        # Current window size
        self.current_width = WINDOW_WIDTH
        self.current_height = WINDOW_HEIGHT
        
        # Load saved notes
        defaults = NSUserDefaults.standardUserDefaults()
        self.saved_notes = defaults.stringForKey_(NOTES_STORAGE_KEY) or ""
        
        # Import and create content manager
        from ..content_manager import ContentManager
        self.content_manager = ContentManager()
        
        # Create input window controller
        self.input_controller = InputWindowController.alloc().initWithMainController_(self)
        
        # Create content list controller
        self.content_list_controller = ContentListController.alloc().initWithMainController_(self)
        
        # Create teleprompter controller
        self.teleprompter_controller = TeleprompterController.alloc().initWithMainController_(self)
        
        # Create window
        self.create_window()
        
        # Create menu bar item
        self.create_menubar()
        
        # Set up global hotkey observer
        self.setup_hotkeys()
        
        return self
    
    def create_window(self):
        """Create the floating notes window with header"""
        frame = NSMakeRect(WINDOW_INITIAL_X, WINDOW_INITIAL_Y, self.current_width, self.current_height)
        
        self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            frame,
            NSBorderlessWindowMask,
            NSBackingStoreBuffered,
            False
        )
        
        self.window.setLevel_(NSFloatingWindowLevel)
        self.window.setOpaque_(False)
        self.window.setHasShadow_(True)
        self.window.setMovableByWindowBackground_(True)
        
        # Set size constraints
        self.window.setMinSize_(NSMakeSize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT))
        self.window.setMaxSize_(NSMakeSize(WINDOW_MAX_WIDTH, WINDOW_MAX_HEIGHT))
        
        # 🔒 SCREEN CAPTURE PROTECTION - Makes window invisible to screen sharing!
        self.window.setSharingType_(NSWindowSharingNone)
        
        # Create container view
        self.container = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, self.current_width, self.current_height))
        
        # Create header/title bar
        self._create_header()
        
        # Create text area
        self._create_text_area()
        
        # Add both to container
        self.container.addSubview_(self.scroll_view)
        self.container.addSubview_(self.header_view)
        
        # Create resize handle in bottom-right corner
        self._create_resize_handle()
        self.container.addSubview_(self.resize_handle)
        
        # Add container to window
        self.window.setContentView_(self.container)
        
        # Update colors based on protection status
        self.update_window_border()
        
        # Initially hidden
        self.window.orderOut_(None)
    
    def _create_header(self):
        """Create the draggable header bar"""
        text_area_height = self.current_height - HEADER_HEIGHT
        header_frame = NSMakeRect(0, text_area_height, self.current_width, HEADER_HEIGHT)
        self.header_view = NSView.alloc().initWithFrame_(header_frame)
        self.header_view.setWantsLayer_(True)
        
        # Title label
        self.title_label = NSTextField.alloc().initWithFrame_(NSMakeRect(10, 0, self.current_width - 80, HEADER_HEIGHT))
        self.title_label.setStringValue_(WINDOW_TITLE)
        self.title_label.setFont_(NSFont.systemFontOfSize_(HEADER_FONT_SIZE))
        self.title_label.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(*TEXT_COLOR_LIGHT))
        self.title_label.setBackgroundColor_(NSColor.clearColor())
        self.title_label.setBezeled_(False)
        self.title_label.setEditable_(False)
        self.title_label.setSelectable_(False)
        self.title_label.setAlignment_(NSLeftTextAlignment)
        
        # Size indicator
        self.size_label = NSTextField.alloc().initWithFrame_(NSMakeRect(self.current_width - 70, 0, 70, HEADER_HEIGHT))
        self.size_label.setStringValue_(SIZE_LABEL_TEXT)
        self.size_label.setFont_(NSFont.systemFontOfSize_(SIZE_LABEL_FONT_SIZE))
        self.size_label.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(*TEXT_COLOR_DIM))
        self.size_label.setBackgroundColor_(NSColor.clearColor())
        self.size_label.setBezeled_(False)
        self.size_label.setEditable_(False)
        self.size_label.setSelectable_(False)
        self.size_label.setAlignment_(NSRightTextAlignment)
        
        self.header_view.addSubview_(self.title_label)
        self.header_view.addSubview_(self.size_label)
    
    def _create_text_area(self):
        """Create the text editing area"""
        text_area_height = self.current_height - HEADER_HEIGHT
        text_frame = NSMakeRect(0, 0, self.current_width, text_area_height)
        self.scroll_view = NSScrollView.alloc().initWithFrame_(text_frame)
        self.text_view = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, self.current_width, text_area_height))
        
        # Configure text view
        self.text_view.setFont_(NSFont.fontWithName_size_(TEXT_FONT_NAME, TEXT_FONT_SIZE))
        self.text_view.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(*TEXT_COLOR_LIGHT))
        self.text_view.setString_(self.saved_notes)
        self.text_view.setDelegate_(self)
        
        # Add to scroll view
        self.scroll_view.setDocumentView_(self.text_view)
        self.scroll_view.setHasVerticalScroller_(True)
    
    def _create_resize_handle(self):
        """Create the resize handle in bottom-right corner"""
        handle_size = 15
        handle_frame = NSMakeRect(
            self.current_width - handle_size, 
            0, 
            handle_size, 
            handle_size
        )
        self.resize_handle = ResizeHandleView.alloc().initWithFrame_controller_(
            handle_frame, 
            self
        )
        self.resize_handle.setWantsLayer_(True)
    
    def create_menubar(self):
        """Create the menu bar status item and menu"""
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
        
        # Window size controls
        increase_size_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Increase Size (⌘+)", "increaseSize:", "+"
        )
        increase_size_item.setTarget_(self)
        
        decrease_size_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Decrease Size (⌘-)", "decreaseSize:", "-"
        )
        decrease_size_item.setTarget_(self)
        
        reset_size_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Reset Size", "resetSize:", ""
        )
        reset_size_item.setTarget_(self)
        
        # Add content menu item
        add_content_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "➕ Add Content...", "showInputWindow:", ""
        )
        add_content_item.setTarget_(self.input_controller)
        
        # Browse content menu item
        browse_content_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "📋 Browse Content...", "showContentList:", ""
        )
        browse_content_item.setTarget_(self.content_list_controller)
        
        # Teleprompter menu item
        teleprompter_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "📺 Teleprompter Mode...", "showTeleprompter:", ""
        )
        teleprompter_item.setTarget_(self.teleprompter_controller)
        
        quit_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Quit Teleporter", "terminate:", ""
        )
        
        menu.addItem_(show_item)
        menu.addItem_(hide_item)
        menu.addItem_(NSMenuItem.separatorItem())
        menu.addItem_(add_content_item)
        menu.addItem_(browse_content_item)
        menu.addItem_(teleprompter_item)
        menu.addItem_(NSMenuItem.separatorItem())
        menu.addItem_(self.protection_item)
        menu.addItem_(NSMenuItem.separatorItem())
        menu.addItem_(increase_size_item)
        menu.addItem_(decrease_size_item)
        menu.addItem_(reset_size_item)
        menu.addItem_(NSMenuItem.separatorItem())
        menu.addItem_(quit_item)
        
        self.status_item.setMenu_(menu)
    
    def setup_hotkeys(self):
        """Set up keyboard event monitoring"""
        NSEvent.addLocalMonitorForEventsMatchingMask_handler_(
            NSEventMaskKeyDown,
            self.handle_key_event
        )
    
    def handle_key_event(self, event):
        """Handle keyboard events"""
        # Check for Escape key
        if event.keyCode() == KEY_CODE_ESCAPE:
            self.hideWindow_(None)
            return None  # Consume event
        
        # Check for Ctrl+N
        if event.modifierFlags() & MODIFIER_CONTROL and event.characters() == "n":
            self.toggleWindow_(None)
            return None
        
        return event
    
    def showWindow_(self, sender):
        """Show the notes window"""
        self.window.makeKeyAndOrderFront_(None)
        NSApp.activateIgnoringOtherApps_(True)
        self.is_visible = True
    
    def hideWindow_(self, sender):
        """Hide the notes window"""
        self.window.orderOut_(None)
        self.is_visible = False
    
    def toggleWindow_(self, sender):
        """Toggle window visibility"""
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
        
        # Also update Browse Content window if it's open
        if hasattr(self, 'content_list_controller') and self.content_list_controller.window is not None:
            self.content_list_controller.update_protection_state()
        
        self.update_status_icon()
        self.update_window_border()
    
    def increaseSize_(self, sender):
        """Increase window size"""
        new_width = min(self.current_width + SIZE_INCREMENT, WINDOW_MAX_WIDTH)
        new_height = min(self.current_height + SIZE_INCREMENT, WINDOW_MAX_HEIGHT)
        
        # Show window if hidden
        if not self.is_visible:
            self.showWindow_(None)
        
        self._resize_window(new_width, new_height)
    
    def decreaseSize_(self, sender):
        """Decrease window size"""
        new_width = max(self.current_width - SIZE_INCREMENT, WINDOW_MIN_WIDTH)
        new_height = max(self.current_height - SIZE_INCREMENT, WINDOW_MIN_HEIGHT)
        
        # Show window if hidden
        if not self.is_visible:
            self.showWindow_(None)
        
        self._resize_window(new_width, new_height)
    
    def resetSize_(self, sender):
        """Reset window to default size"""
        # Show window if hidden
        if not self.is_visible:
            self.showWindow_(None)
        
        self._resize_window(WINDOW_WIDTH, WINDOW_HEIGHT)
    
    def _resize_window(self, new_width, new_height):
        """Resize the window and update all subviews"""
        if new_width == self.current_width and new_height == self.current_height:
            return
        
        self.current_width = new_width
        self.current_height = new_height
        
        # Get current window position
        frame = self.window.frame()
        
        # Update window frame (keep same origin)
        new_frame = NSMakeRect(frame.origin.x, frame.origin.y, new_width, new_height)
        self.window.setFrame_display_animate_(new_frame, True, True)
        
        # Update container
        self.container.setFrame_(NSMakeRect(0, 0, new_width, new_height))
        
        # Update header
        text_area_height = new_height - HEADER_HEIGHT
        self.header_view.setFrame_(NSMakeRect(0, text_area_height, new_width, HEADER_HEIGHT))
        self.title_label.setFrame_(NSMakeRect(10, 0, new_width - 80, HEADER_HEIGHT))
        self.size_label.setFrame_(NSMakeRect(new_width - 70, 0, 70, HEADER_HEIGHT))
        
        # Update text area
        self.scroll_view.setFrame_(NSMakeRect(0, 0, new_width, text_area_height))
        text_view_frame = self.text_view.frame()
        text_view_frame.size.width = new_width
        text_view_frame.size.height = text_area_height
        self.text_view.setFrame_(text_view_frame)
        
        # Update resize handle position
        handle_size = 15
        self.resize_handle.setFrame_(NSMakeRect(
            new_width - handle_size, 
            0, 
            handle_size, 
            handle_size
        ))
    
    def update_status_icon(self):
        """Update menu bar icon based on protection status"""
        if self.is_protected:
            self.status_item.setTitle_(ICON_PROTECTED)
        else:
            self.status_item.setTitle_(ICON_NORMAL)
    
    def update_window_border(self):
        """Update window colors based on protection status"""
        if self.is_protected:
            # Green-tinted when protected
            self.header_view.layer().setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*PROTECTED_HEADER_COLOR).CGColor()
            )
            self.window.setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*PROTECTED_WINDOW_BG)
            )
            self.text_view.setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*PROTECTED_TEXT_BG)
            )
        else:
            # Gray when not protected
            self.header_view.layer().setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*NORMAL_HEADER_COLOR).CGColor()
            )
            self.window.setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*NORMAL_WINDOW_BG)
            )
            self.text_view.setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*NORMAL_TEXT_BG)
            )
    
    def textDidChange_(self, notification):
        """Auto-save notes when text changes"""
        text = self.text_view.string()
        defaults = NSUserDefaults.standardUserDefaults()
        defaults.setObject_forKey_(text, NOTES_STORAGE_KEY)
        defaults.synchronize()
    
    def terminate_(self, sender):
        """Quit the application"""
        NSApp.terminate_(sender)
