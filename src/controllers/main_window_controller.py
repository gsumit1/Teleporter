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
from .content_list_controller import ContentListController
from .settings_controller import SettingsController
from .license_controller import LicenseController
from .interview_assistant_controller import InterviewAssistantController
from .llm_settings_controller import LLMSettingsController
from .coding_solver_controller import CodingSolverController
from ..license_manager import LicenseManager
from ..update_manager import UpdateManager

logger = logging.getLogger(__name__)


class MainWindowController(NSObject):
    """Controller for the floating notes window"""
    
    def init(self):
        self = objc.super(MainWindowController, self).init()
        if self is None:
            return None
        
        self.is_visible = False
        self.is_protected = True  # Screen capture protection enabled by default
        
        # Cache color objects to prevent memory issues
        self.cached_colors = {}
        
        # Current window size
        self.current_width = WINDOW_WIDTH
        self.current_height = WINDOW_HEIGHT
        
        # Load saved notes
        defaults = NSUserDefaults.standardUserDefaults()
        self.saved_notes = defaults.stringForKey_(NOTES_STORAGE_KEY) or ""
        
        # Import and create content manager
        from ..content_manager import ContentManager
        self.content_manager = ContentManager()
        
        # Create content list controller
        self.content_list_controller = ContentListController.alloc().initWithMainController_(self)
        
        # Create settings controller
        self.settings_controller = SettingsController.alloc().initWithMainController_(self)
        
        # Create license controller and manager
        self.license_controller = LicenseController.alloc().initWithMainController_(self)
        self.license_manager = LicenseManager()
        
        # Create update manager
        self.update_manager = UpdateManager.alloc().init()
        
        # Create Interview Assistant controller
        self.interview_assistant_controller = InterviewAssistantController.alloc().initWithMainController_(self)
        
        # Create LLM Settings controller
        self.llm_settings_controller = LLMSettingsController.alloc().initWithMainController_(self)
        
        # Create Coding Solver controller
        self.coding_solver_controller = CodingSolverController.alloc().initWithMainController_(self)
        
        # Create window
        self.create_window()
        
        # Apply saved settings
        self.apply_settings()
        
        # Create menu bar item
        self.create_menubar()
        
        # Set up global hotkey observer
        self.setup_hotkeys()
        
        # Check license status on startup
        self.check_license_status()
        
        # Check for updates in background
        self.check_for_updates_on_startup()
        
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
        
        # Check if licensed
        if self.license_manager.is_licensed():
            # Full menu for licensed users
            # Interview Assistant menu items
            # interview_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            #     "🎙️ Assistant", "toggleAssistant:", ""
            # )
            # interview_item.setTarget_(self.interview_assistant_controller)
            
            llm_settings_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
                "🤖 Settings...", "showLLMSettings:", ""
            )
            llm_settings_item.setTarget_(self.llm_settings_controller)
            
            # Coding Problem Solver menu item (shortcut: ⌃⌥C)
            coding_solver_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
                "🧩 Solver...", "showCodingSolver:", "c"
            )
            # NSEventModifierFlagControl (1<<18) | NSEventModifierFlagOption (1<<19)
            coding_solver_item.setKeyEquivalentModifierMask_((1 << 18) | (1 << 19))
            coding_solver_item.setTarget_(self.coding_solver_controller)
            
            # Toggle protection menu item
            self.protection_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
                "🔒 Protection: ON", "toggleProtection:", ""
            )
            self.protection_item.setTarget_(self)
            
            # Browse content menu item
            # browse_content_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            #     "📋 Browse Content...", "showContentList:", ""
            # )
            # browse_content_item.setTarget_(self.content_list_controller)
            
            # # Manage content menu item
            # manage_content_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            #     "📝 Manage Content...", "showManageContent:", ""
            # )
            # manage_content_item.setTarget_(self.content_list_controller)
            
            # # Add Content menu item
            # add_content_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            #     "➕ Add Content...", "addContent:", ""
            # )
            # add_content_item.setTarget_(self.content_list_controller)
            
            # # Open Database menu item
            # open_db_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            #     "💾 Open Database Folder", "openDatabase:", ""
            # )
            # open_db_item.setTarget_(self.content_list_controller)
            
            # Settings menu item
            settings_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
                "⚙️ Settings...", "showSettings:", ","
            )
            settings_item.setTarget_(self.settings_controller)
            
            # License menu item
            license_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
                "🔑 License...", "showLicense:", ""
            )
            license_item.setTarget_(self.license_controller)
            
            # Check for Updates menu item
            update_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
                "🔄 Check for Updates...", "checkForUpdates:", ""
            )
            update_item.setTarget_(self)
            
            quit_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
                "Quit PrepPro", "terminate:", ""
            )
            
            # menu.addItem_(browse_content_item)
            # menu.addItem_(manage_content_item)
            # menu.addItem_(add_content_item)
            # menu.addItem_(open_db_item)
            # menu.addItem_(NSMenuItem.separatorItem())
            # menu.addItem_(interview_item)
            
            menu.addItem_(coding_solver_item)
            menu.addItem_(NSMenuItem.separatorItem())
            menu.addItem_(llm_settings_item)
            menu.addItem_(settings_item)
            menu.addItem_(license_item)
            menu.addItem_(NSMenuItem.separatorItem())
            menu.addItem_(update_item)
            menu.addItem_(NSMenuItem.separatorItem())
            menu.addItem_(self.protection_item)
            menu.addItem_(NSMenuItem.separatorItem())
            menu.addItem_(quit_item)
        else:
            # Limited menu for unlicensed users
            # License menu item
            license_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
                "🔑 Activate License...", "showLicense:", ""
            )
            license_item.setTarget_(self.license_controller)
            
            quit_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
                "Quit PrepPro", "terminate:", ""
            )
            
            menu.addItem_(license_item)
            menu.addItem_(NSMenuItem.separatorItem())
            menu.addItem_(quit_item)
        
        self.status_item.setMenu_(menu)
    
    def setup_hotkeys(self):
        """Set up keyboard event monitoring"""
        NSEvent.addLocalMonitorForEventsMatchingMask_handler_(
            NSEventMaskKeyDown,
            self.handle_key_event
        )
        # Global hotkey: ⌃⌥C opens Coding Problem Solver from any app
        NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(
            NSEventMaskKeyDown,
            self.handle_global_key_event
        )

    @objc.python_method
    def handle_global_key_event(self, event):
        """Global hotkey handler (fires even when app is not frontmost)."""
        try:
            ctrl = 1 << 18
            option = 1 << 19
            required = ctrl | option
            # Mask out caps-lock / numeric-pad bits, then check Ctrl+Option are both present
            mods = event.modifierFlags() & 0xFFFF0000
            if (mods & required) == required:
                chars = (event.charactersIgnoringModifiers() or "").lower()
                if chars == "c":
                    NSApp.activateIgnoringOtherApps_(True)
                    self.coding_solver_controller.showCodingSolver_(None)
        except Exception as e:
            logger.error("Global hotkey error: %s" % e)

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

        # ⌃⌥C → Coding Problem Solver
        ctrl = 1 << 18
        option = 1 << 19
        mods = event.modifierFlags() & 0xFFFF0000
        if (mods & (ctrl | option)) == (ctrl | option):
            chars = (event.charactersIgnoringModifiers() or "").lower()
            if chars == "c":
                self.coding_solver_controller.showCodingSolver_(None)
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
        # Block if not licensed
        if not self.license_manager.is_licensed():
            return
            
        if self.is_visible:
            self.hideWindow_(None)
        else:
            self.showWindow_(None)
    
    def toggleProtection_(self, sender):
        """Toggle screen capture protection on/off"""
        # Block if not licensed
        if not self.license_manager.is_licensed():
            return
            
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
        
        # Also update Interview Assistant window if it's active
        if hasattr(self, 'interview_assistant') and self.interview_assistant and self.interview_assistant.main_window:
            self.interview_assistant.update_protection_state()
        
        # Also update Coding Solver window if it's open
        if hasattr(self, 'coding_solver_controller') and self.coding_solver_controller and self.coding_solver_controller.window is not None:
            self.coding_solver_controller.update_protection_state()
        
        self.update_status_icon()
        self.update_window_border()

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
        from AppKit import NSImage
        
        if self.is_protected:
            # Use shield symbol for protected mode
            image = NSImage.imageWithSystemSymbolName_accessibilityDescription_("shield.fill", None)
        else:
            # Use shield with slash for normal mode
            image = NSImage.imageWithSystemSymbolName_accessibilityDescription_("shield.slash", None)
        
        if image:
            # Set template mode for proper menu bar appearance
            image.setTemplate_(True)
            self.status_item.setImage_(image)
            self.status_item.setTitle_("")  # Clear text when using image
        else:
            # Fallback to emoji if SF Symbols not available
            if self.is_protected:
                self.status_item.setTitle_(ICON_PROTECTED)
            else:
                self.status_item.setTitle_(ICON_NORMAL)
    
    def _get_cached_color(self, key, r, g, b, a):
        """Get or create a cached NSColor object"""
        color_key = f"{key}_{r}_{g}_{b}_{a}"
        if color_key not in self.cached_colors:
            self.cached_colors[color_key] = NSColor.colorWithCalibratedRed_green_blue_alpha_(r, g, b, a)
        return self.cached_colors[color_key]
    
    def update_window_border(self):
        """Update window colors based on protection status"""
        defaults = NSUserDefaults.standardUserDefaults()
        
        if self.is_protected:
            # Get protected colors from settings or use defaults
            header_r = defaults.floatForKey_("ProtectedHeaderColor_R")
            if header_r == 0.0 and defaults.objectForKey_("ProtectedHeaderColor_R") is None:
                header_r = PROTECTED_HEADER_COLOR[0]
            header_g = defaults.floatForKey_("ProtectedHeaderColor_G")
            if header_g == 0.0 and defaults.objectForKey_("ProtectedHeaderColor_G") is None:
                header_g = PROTECTED_HEADER_COLOR[1]
            header_b = defaults.floatForKey_("ProtectedHeaderColor_B")
            if header_b == 0.0 and defaults.objectForKey_("ProtectedHeaderColor_B") is None:
                header_b = PROTECTED_HEADER_COLOR[2]
            
            window_r = defaults.floatForKey_("ProtectedWindowBG_R")
            if window_r == 0.0 and defaults.objectForKey_("ProtectedWindowBG_R") is None:
                window_r = PROTECTED_WINDOW_BG[0]
            window_g = defaults.floatForKey_("ProtectedWindowBG_G")
            if window_g == 0.0 and defaults.objectForKey_("ProtectedWindowBG_G") is None:
                window_g = PROTECTED_WINDOW_BG[1]
            window_b = defaults.floatForKey_("ProtectedWindowBG_B")
            if window_b == 0.0 and defaults.objectForKey_("ProtectedWindowBG_B") is None:
                window_b = PROTECTED_WINDOW_BG[2]
            
            text_r = defaults.floatForKey_("ProtectedTextBG_R")
            if text_r == 0.0 and defaults.objectForKey_("ProtectedTextBG_R") is None:
                text_r = PROTECTED_TEXT_BG[0]
            text_g = defaults.floatForKey_("ProtectedTextBG_G")
            if text_g == 0.0 and defaults.objectForKey_("ProtectedTextBG_G") is None:
                text_g = PROTECTED_TEXT_BG[1]
            text_b = defaults.floatForKey_("ProtectedTextBG_B")
            if text_b == 0.0 and defaults.objectForKey_("ProtectedTextBG_B") is None:
                text_b = PROTECTED_TEXT_BG[2]
            
            header_color = self._get_cached_color('p_header', header_r, header_g, header_b, PROTECTED_HEADER_COLOR[3])
            window_color = self._get_cached_color('p_window', window_r, window_g, window_b, PROTECTED_WINDOW_BG[3])
            text_color = self._get_cached_color('p_text', text_r, text_g, text_b, PROTECTED_TEXT_BG[3])
            
            # Use setBackgroundColor instead of CGColor to avoid memory issues
            self.header_view.setBackgroundColor_(header_color)
            self.window.setBackgroundColor_(window_color)
            self.text_view.setBackgroundColor_(text_color)
        else:
            # Get normal colors from settings or use defaults
            header_r = defaults.floatForKey_("NormalHeaderColor_R")
            if header_r == 0.0 and defaults.objectForKey_("NormalHeaderColor_R") is None:
                header_r = NORMAL_HEADER_COLOR[0]
            header_g = defaults.floatForKey_("NormalHeaderColor_G")
            if header_g == 0.0 and defaults.objectForKey_("NormalHeaderColor_G") is None:
                header_g = NORMAL_HEADER_COLOR[1]
            header_b = defaults.floatForKey_("NormalHeaderColor_B")
            if header_b == 0.0 and defaults.objectForKey_("NormalHeaderColor_B") is None:
                header_b = NORMAL_HEADER_COLOR[2]
            
            window_r = defaults.floatForKey_("NormalWindowBG_R")
            if window_r == 0.0 and defaults.objectForKey_("NormalWindowBG_R") is None:
                window_r = NORMAL_WINDOW_BG[0]
            window_g = defaults.floatForKey_("NormalWindowBG_G")
            if window_g == 0.0 and defaults.objectForKey_("NormalWindowBG_G") is None:
                window_g = NORMAL_WINDOW_BG[1]
            window_b = defaults.floatForKey_("NormalWindowBG_B")
            if window_b == 0.0 and defaults.objectForKey_("NormalWindowBG_B") is None:
                window_b = NORMAL_WINDOW_BG[2]
            
            text_r = defaults.floatForKey_("NormalTextBG_R")
            if text_r == 0.0 and defaults.objectForKey_("NormalTextBG_R") is None:
                text_r = NORMAL_TEXT_BG[0]
            text_g = defaults.floatForKey_("NormalTextBG_G")
            if text_g == 0.0 and defaults.objectForKey_("NormalTextBG_G") is None:
                text_g = NORMAL_TEXT_BG[1]
            text_b = defaults.floatForKey_("NormalTextBG_B")
            if text_b == 0.0 and defaults.objectForKey_("NormalTextBG_B") is None:
                text_b = NORMAL_TEXT_BG[2]
            
            header_color = self._get_cached_color('n_header', header_r, header_g, header_b, NORMAL_HEADER_COLOR[3])
            window_color = self._get_cached_color('n_window', window_r, window_g, window_b, NORMAL_WINDOW_BG[3])
            text_color = self._get_cached_color('n_text', text_r, text_g, text_b, NORMAL_TEXT_BG[3])
            
            # Use setBackgroundColor instead of CGColor to avoid memory issues
            self.header_view.setBackgroundColor_(header_color)
            self.window.setBackgroundColor_(window_color)
            self.text_view.setBackgroundColor_(text_color)
    
    def textDidChange_(self, notification):
        """Auto-save notes when text changes"""
        text = self.text_view.string()
        defaults = NSUserDefaults.standardUserDefaults()
        defaults.setObject_forKey_(text, NOTES_STORAGE_KEY)
        defaults.synchronize()
    
    def apply_settings(self):
        """Apply settings from user defaults"""
        try:
            defaults = NSUserDefaults.standardUserDefaults()
            
            # Clear color caches to force fresh colors from new settings
            self.cached_colors = {}
            if hasattr(self, 'content_list_controller') and self.content_list_controller:
                self.content_list_controller.cached_colors = {}
            
            # Get font size
            font_size = defaults.integerForKey_("DefaultFontSize")
            if font_size == 0:
                font_size = TEXT_FONT_SIZE
            
            # Apply font size to text view
            self.text_view.setFont_(NSFont.fontWithName_size_(TEXT_FONT_NAME, font_size))
            
            # Update colors
            self.update_window_border()
            
            # Update content list controller if it exists
            if hasattr(self, 'content_list_controller') and self.content_list_controller:
                self.content_list_controller.update_protection_state()
            
            # Update Interview Assistant colors if it exists
            if hasattr(self, 'interview_assistant') and self.interview_assistant:
                self.interview_assistant.apply_settings()
            
            logger.info("Settings applied successfully")
            
        except Exception as e:
            logger.error("Error applying settings: %s" % str(e))
            import traceback
            traceback.print_exc()
    
    def check_license_status(self):
        """Check license status on startup and show window if needed"""
        try:
            if not self.license_manager.is_licensed():
                # No license - show license window immediately
                logger.info("No license found - showing license window")
                # Delay showing license window to let app fully load
                from AppKit import NSTimer
                NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
                    1.0, self, "showLicenseWindowDelayed:", None, False
                )
            else:
                logger.info("License active")
        except Exception as e:
            logger.error(f"Error checking license status: {e}")
    
    def showLicenseWindowDelayed_(self, timer):
        """Show license window after delay"""
        self.license_controller.showLicenseWindow_(None)
    
    def updateLicenseStatus(self):
        """Called when license status changes"""
        logger.info("License status updated")
        # Rebuild menu with full options
        self.create_menubar()
        # Update icon
        self.update_status_icon()
    
    def check_for_updates_on_startup(self):
        """Check for updates on startup (in background)"""
        try:
            if self.update_manager.should_check_for_updates():
                # Delay update check to not slow down startup
                from AppKit import NSTimer
                NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
                    3.0, self, "performUpdateCheck:", None, False
                )
        except Exception as e:
            logger.error(f"Error scheduling update check: {e}")
    
    def performUpdateCheck_(self, timer):
        """Perform update check in background"""
        try:
            self.update_manager.update_last_check_time()
            self.update_manager.check_for_updates_silently()
        except Exception as e:
            logger.error(f"Error checking for updates: {e}")
    
    def checkForUpdates_(self, sender):
        """Manual update check triggered from menu"""
        # Block if not licensed
        if not self.license_manager.is_licensed():
            return
            
        try:
            update_available, version, download_url, release_notes = self.update_manager.check_for_updates(
                show_no_update_alert=True
            )
            
            if update_available and not self.update_manager.should_skip_version(version):
                self.update_manager.prompt_for_update(version, download_url, release_notes)
        except Exception as e:
            logger.error(f"Error checking for updates: {e}")
    
    def terminate_(self, sender):
        """Quit the application"""
        NSApp.terminate_(sender)
