"""
License Controller - Handle license activation UI for CodePro
"""

import logging
from AppKit import (
    NSWindow, NSView, NSTextField, NSButton, NSTextView, NSScrollView,
    NSMakeRect, NSFont, NSTitledWindowMask, NSClosableWindowMask,
    NSBackingStoreBuffered, NSFloatingWindowLevel, NSBezelStyleRounded,
    NSColor, NSTextFieldSquareBezel, NSAlert, NSInformationalAlertStyle
)
from Foundation import NSObject
import objc
from ..license_manager import LicenseManager

logger = logging.getLogger(__name__)


class LicenseController(NSObject):
    """Controller for license activation window"""
    
    def initWithMainController_(self, main_controller):
        self = objc.super(LicenseController, self).init()
        if self is None:
            return None
        
        self.main_controller = main_controller
        self.license_manager = LicenseManager()
        self.window = None
        return self
    
    def showLicenseWindow_(self, sender):
        """Show license activation window"""
        if self.window is None:
            self._create_window()
        
        # Update display with current license status
        self._update_license_display()
        
        self.window.makeKeyAndOrderFront_(None)
    
    def _create_window(self):
        """Create the license window UI"""
        frame = NSMakeRect(100, 100, 550, 450)
        style_mask = NSTitledWindowMask | NSClosableWindowMask
        
        self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            frame,
            style_mask,
            NSBackingStoreBuffered,
            False
        )
        
        self.window.setTitle_("CodePro License")
        self.window.setLevel_(NSFloatingWindowLevel)
        
        content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 550, 450))
        
        # Title
        title_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 400, 510, 35))
        title_label.setStringValue_("🛡️ Activate CodePro")
        title_label.setBezeled_(False)
        title_label.setDrawsBackground_(False)
        title_label.setEditable_(False)
        title_label.setFont_(NSFont.boldSystemFontOfSize_(24))
        title_label.setAlignment_(1)  # Center
        
        # Status label
        self.status_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 360, 510, 30))
        self.status_label.setStringValue_("Enter your license key to activate")
        self.status_label.setBezeled_(False)
        self.status_label.setDrawsBackground_(False)
        self.status_label.setEditable_(False)
        self.status_label.setAlignment_(1)  # Center
        self.status_label.setFont_(NSFont.systemFontOfSize_(14))
        
        # License key input label
        key_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 320, 100, 20))
        key_label.setStringValue_("License Key:")
        key_label.setBezeled_(False)
        key_label.setDrawsBackground_(False)
        key_label.setEditable_(False)
        key_label.setFont_(NSFont.boldSystemFontOfSize_(13))
        
        # License key input
        self.license_input = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 285, 510, 30))
        self.license_input.setPlaceholderString_("Enter your Gumroad license key")
        self.license_input.setFont_(NSFont.systemFontOfSize_(14))
        
        # Activate button
        self.activate_button = NSButton.alloc().initWithFrame_(NSMakeRect(175, 235, 200, 38))
        self.activate_button.setTitle_("Activate License")
        self.activate_button.setBezelStyle_(NSBezelStyleRounded)
        self.activate_button.setTarget_(self)
        self.activate_button.setAction_("activateLicense:")
        self.activate_button.setKeyEquivalent_("\\r")  # Enter key
        
        # Info text view
        info_scroll = NSScrollView.alloc().initWithFrame_(NSMakeRect(20, 80, 510, 140))
        info_scroll.setHasVerticalScroller_(True)
        info_scroll.setBorderType_(NSTextFieldSquareBezel)
        
        self.info_text = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, 510, 140))
        self.info_text.setEditable_(False)
        self.info_text.setSelectable_(True)
        self.info_text.setFont_(NSFont.systemFontOfSize_(12))
        info_scroll.setDocumentView_(self.info_text)
        
        # Close button (centered)
        close_button = NSButton.alloc().initWithFrame_(NSMakeRect(175, 25, 200, 35))
        close_button.setTitle_("Close")
        close_button.setBezelStyle_(NSBezelStyleRounded)
        close_button.setTarget_(self)
        close_button.setAction_("closeWindow:")
        
        # Add all to content view
        content_view.addSubview_(title_label)
        content_view.addSubview_(self.status_label)
        content_view.addSubview_(key_label)
        content_view.addSubview_(self.license_input)
        content_view.addSubview_(self.activate_button)
        content_view.addSubview_(info_scroll)
        content_view.addSubview_(close_button)
        
        self.window.setContentView_(content_view)
    
    def _update_license_display(self):
        """Update the license status display"""
        if self.license_manager.is_licensed():
            license_info = self.license_manager.get_stored_license()
            self.status_label.setStringValue_("✓ License Activated")
            self.status_label.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.0, 0.6, 0.0, 1.0))
            
            activation_date = license_info.get('activation_date', 'Unknown')
            if activation_date and activation_date != 'Unknown':
                try:
                    from datetime import datetime
                    date_obj = datetime.fromisoformat(activation_date)
                    activation_date = date_obj.strftime("%B %d, %Y")
                except:
                    pass
            
            info = f"""License Status: ACTIVATED ✓

Email: {license_info['email']}
Activated: {activation_date}

Thank you for using CodePro!

You have lifetime access to all features and updates.

For support or questions:
support@codepro.com
"""
            
            self.info_text.setString_(info)
            self.license_input.setEnabled_(False)
            self.activate_button.setEnabled_(False)
            self.activate_button.setTitle_("Already Activated")
        else:
            self.status_label.setStringValue_("License Required - Please activate")
            self.status_label.setTextColor_(NSColor.redColor())
            
            info = """Welcome to CodePro! 🛡️

Activation Required

Enter your license key to unlock:

✨ Features:
• Screen-share invisible notes
• Teleprompter mode with timer
• Auto-scroll with focus bar
• Save unlimited content to database
• Customizable colors & transparency
• Keyboard shortcuts (⌃N, Esc)

Lifetime access with all future updates included.

For support:
support@codepro.com
"""
            
            self.info_text.setString_(info)
            self.license_input.setEnabled_(True)
            self.activate_button.setEnabled_(True)
            self.activate_button.setTitle_("Activate License")
    
    def activateLicense_(self, sender):
        """Activate license with user input"""
        license_key = self.license_input.stringValue().strip()
        
        if not license_key:
            self._show_error("Please enter a license key")
            return
        
        # Show loading state
        original_title = self.activate_button.title()
        self.activate_button.setTitle_("Validating...")
        self.activate_button.setEnabled_(False)
        self.status_label.setStringValue_("Connecting to Gumroad...")
        self.status_label.setTextColor_(NSColor.grayColor())
        
        # Process events to update UI
        from AppKit import NSApp
        NSApp.updateWindows()
        
        # Validate license
        success, message, license_data = self.license_manager.validate_license_key(license_key)
        
        if success:
            self.status_label.setStringValue_("✓ " + message)
            self.status_label.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.0, 0.6, 0.0, 1.0))
            self._update_license_display()
            
            # Show success alert
            alert = NSAlert.alloc().init()
            alert.setMessageText_("License Activated!")
            alert.setInformativeText_("Thank you for purchasing CodePro. You now have lifetime access to all features and updates!")
            alert.setAlertStyle_(NSInformationalAlertStyle)
            alert.addButtonWithTitle_("OK")
            alert.runModal()
            
            # Update main app status
            if hasattr(self.main_controller, 'updateLicenseStatus'):
                self.main_controller.updateLicenseStatus()
        else:
            self._show_error(message)
            self.activate_button.setTitle_(original_title)
            self.activate_button.setEnabled_(True)
    
    def _show_error(self, message):
        """Show error message"""
        self.status_label.setStringValue_("✗ " + message)
        self.status_label.setTextColor_(NSColor.redColor())
    
    def closeWindow_(self, sender):
        """Close the license window"""
        if self.window:
            self.window.orderOut_(None)
