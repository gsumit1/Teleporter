"""
Settings Controller
Manages user preferences and settings
"""

import logging
from AppKit import (
    NSWindow, NSView, NSTextField, NSButton, NSColorWell, NSSlider,
    NSMakeRect, NSFont, NSTitledWindowMask, NSClosableWindowMask,
    NSMiniaturizableWindowMask, NSBackingStoreBuffered, NSFloatingWindowLevel,
    NSBezelStyleRounded, NSColor
)
from Foundation import NSObject, NSUserDefaults
import objc

logger = logging.getLogger(__name__)


class SettingsController(NSObject):
    """Controller for settings window"""
    
    def initWithMainController_(self, main_controller):
        self = objc.super(SettingsController, self).init()
        if self is None:
            return None
        
        self.main_controller = main_controller
        self.window = None
        self.defaults = NSUserDefaults.standardUserDefaults()
        # Cache color objects to prevent deallocation issues
        self.cached_colors = {}
        # Flag to track if we should apply settings after window closes
        self.should_apply_settings = False
        return self
    
    def showSettings_(self, sender):
        """Show the settings window"""
        logger.info("Opening Settings window")
        try:
            # Always create a new window (don't try to reuse)
            # This avoids issues with accessing closed/deallocated windows
            if self.window is not None:
                try:
                    self.window.close()
                except:
                    pass
                self.window = None
            
            # Clear color cache before creating new window
            self.cached_colors = {}
            
            logger.info("Creating new settings window")
            
            # Create window
            frame = NSMakeRect(200, 300, 600, 500)
            style_mask = NSTitledWindowMask | NSClosableWindowMask | NSMiniaturizableWindowMask
            
            self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
                frame,
                style_mask,
                NSBackingStoreBuffered,
                False
            )
            
            self.window.setTitle_("Teleporter Settings")
            self.window.setLevel_(NSFloatingWindowLevel)
            
            content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 600, 500))
            
            # Title
            title = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 450, 560, 30))
            title.setStringValue_("⚙️ Settings")
            title.setBezeled_(False)
            title.setDrawsBackground_(False)
            title.setEditable_(False)
            title.setFont_(NSFont.boldSystemFontOfSize_(20))
            
            # Section: Protected Mode Colors
            y_pos = 400
            section1 = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 560, 25))
            section1.setStringValue_("Protected Mode Colors (Light Sky Blue)")
            section1.setBezeled_(False)
            section1.setDrawsBackground_(False)
            section1.setEditable_(False)
            section1.setFont_(NSFont.boldSystemFontOfSize_(14))
            
            # Header Color
            y_pos -= 40
            header_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 200, 20))
            header_label.setStringValue_("Header Color:")
            header_label.setBezeled_(False)
            header_label.setDrawsBackground_(False)
            header_label.setEditable_(False)
            
            self.protected_header_color = NSColorWell.alloc().initWithFrame_(NSMakeRect(250, y_pos - 5, 60, 30))
            self.protected_header_color.setColor_(self._get_color("ProtectedHeaderColor", (0.3, 0.6, 0.8)))
            
            # Window Background
            y_pos -= 40
            window_bg_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 200, 20))
            window_bg_label.setStringValue_("Window Background:")
            window_bg_label.setBezeled_(False)
            window_bg_label.setDrawsBackground_(False)
            window_bg_label.setEditable_(False)
            
            self.protected_window_bg = NSColorWell.alloc().initWithFrame_(NSMakeRect(250, y_pos - 5, 60, 30))
            self.protected_window_bg.setColor_(self._get_color("ProtectedWindowBG", (0.5, 0.75, 0.9)))
            
            # Text Background
            y_pos -= 40
            text_bg_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 200, 20))
            text_bg_label.setStringValue_("Text Background:")
            text_bg_label.setBezeled_(False)
            text_bg_label.setDrawsBackground_(False)
            text_bg_label.setEditable_(False)
            
            self.protected_text_bg = NSColorWell.alloc().initWithFrame_(NSMakeRect(250, y_pos - 5, 60, 30))
            self.protected_text_bg.setColor_(self._get_color("ProtectedTextBG", (0.55, 0.8, 0.95)))
            
            # Section: Normal Mode Colors
            y_pos -= 60
            section2 = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 560, 25))
            section2.setStringValue_("Normal Mode Colors (Gray)")
            section2.setBezeled_(False)
            section2.setDrawsBackground_(False)
            section2.setEditable_(False)
            section2.setFont_(NSFont.boldSystemFontOfSize_(14))
            
            # Header Color
            y_pos -= 40
            normal_header_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 200, 20))
            normal_header_label.setStringValue_("Header Color:")
            normal_header_label.setBezeled_(False)
            normal_header_label.setDrawsBackground_(False)
            normal_header_label.setEditable_(False)
            
            self.normal_header_color = NSColorWell.alloc().initWithFrame_(NSMakeRect(250, y_pos - 5, 60, 30))
            self.normal_header_color.setColor_(self._get_color("NormalHeaderColor", (0.25, 0.25, 0.25)))
            
            # Window Background
            y_pos -= 40
            normal_window_bg_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 200, 20))
            normal_window_bg_label.setStringValue_("Window Background:")
            normal_window_bg_label.setBezeled_(False)
            normal_window_bg_label.setDrawsBackground_(False)
            normal_window_bg_label.setEditable_(False)
            
            self.normal_window_bg = NSColorWell.alloc().initWithFrame_(NSMakeRect(250, y_pos - 5, 60, 30))
            self.normal_window_bg.setColor_(self._get_color("NormalWindowBG", (0.3, 0.3, 0.3)))
            
            # Text Background
            y_pos -= 40
            normal_text_bg_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 200, 20))
            normal_text_bg_label.setStringValue_("Text Background:")
            normal_text_bg_label.setBezeled_(False)
            normal_text_bg_label.setDrawsBackground_(False)
            normal_text_bg_label.setEditable_(False)
            
            self.normal_text_bg = NSColorWell.alloc().initWithFrame_(NSMakeRect(250, y_pos - 5, 60, 30))
            self.normal_text_bg.setColor_(self._get_color("NormalTextBG", (0.35, 0.35, 0.35)))
            
            # Section: Text Settings
            y_pos -= 60
            section3 = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 560, 25))
            section3.setStringValue_("Text Settings")
            section3.setBezeled_(False)
            section3.setDrawsBackground_(False)
            section3.setEditable_(False)
            section3.setFont_(NSFont.boldSystemFontOfSize_(14))
            
            # Default Font Size
            y_pos -= 40
            font_size_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 200, 20))
            font_size_label.setStringValue_("Default Font Size:")
            font_size_label.setBezeled_(False)
            font_size_label.setDrawsBackground_(False)
            font_size_label.setEditable_(False)
            
            current_size = self.defaults.integerForKey_("DefaultFontSize")
            if current_size == 0:
                current_size = 11
            
            self.font_size_slider = NSSlider.alloc().initWithFrame_(NSMakeRect(250, y_pos - 5, 200, 25))
            self.font_size_slider.setMinValue_(8)
            self.font_size_slider.setMaxValue_(24)
            self.font_size_slider.setIntegerValue_(current_size)
            self.font_size_slider.setTarget_(self)
            self.font_size_slider.setAction_("fontSizeChanged:")
            
            self.font_size_value = NSTextField.alloc().initWithFrame_(NSMakeRect(460, y_pos, 40, 20))
            self.font_size_value.setStringValue_(str(current_size))
            self.font_size_value.setBezeled_(False)
            self.font_size_value.setDrawsBackground_(False)
            self.font_size_value.setEditable_(False)
            
            # Buttons
            y_pos = 20
            cancel_button = NSButton.alloc().initWithFrame_(NSMakeRect(350, y_pos, 100, 32))
            cancel_button.setTitle_("Cancel")
            cancel_button.setBezelStyle_(NSBezelStyleRounded)
            cancel_button.setTarget_(self)
            cancel_button.setAction_("cancel:")
            
            save_button = NSButton.alloc().initWithFrame_(NSMakeRect(460, y_pos, 120, 32))
            save_button.setTitle_("Save & Apply")
            save_button.setBezelStyle_(NSBezelStyleRounded)
            save_button.setTarget_(self)
            save_button.setAction_("saveSettings:")
            save_button.setKeyEquivalent_("\\r")
            
            reset_button = NSButton.alloc().initWithFrame_(NSMakeRect(20, y_pos, 150, 32))
            reset_button.setTitle_("Reset to Defaults")
            reset_button.setBezelStyle_(NSBezelStyleRounded)
            reset_button.setTarget_(self)
            reset_button.setAction_("resetToDefaults:")
            
            # Add all to content view
            content_view.addSubview_(title)
            content_view.addSubview_(section1)
            content_view.addSubview_(header_label)
            content_view.addSubview_(self.protected_header_color)
            content_view.addSubview_(window_bg_label)
            content_view.addSubview_(self.protected_window_bg)
            content_view.addSubview_(text_bg_label)
            content_view.addSubview_(self.protected_text_bg)
            content_view.addSubview_(section2)
            content_view.addSubview_(normal_header_label)
            content_view.addSubview_(self.normal_header_color)
            content_view.addSubview_(normal_window_bg_label)
            content_view.addSubview_(self.normal_window_bg)
            content_view.addSubview_(normal_text_bg_label)
            content_view.addSubview_(self.normal_text_bg)
            content_view.addSubview_(section3)
            content_view.addSubview_(font_size_label)
            content_view.addSubview_(self.font_size_slider)
            content_view.addSubview_(self.font_size_value)
            content_view.addSubview_(cancel_button)
            content_view.addSubview_(save_button)
            content_view.addSubview_(reset_button)
            
            self.window.setContentView_(content_view)
            # Don't set delegate - will manage window lifecycle manually
            self.window.makeKeyAndOrderFront_(None)
            
        except Exception as e:
            logger.error("Error opening Settings window: %s" % str(e))
            import traceback
            traceback.print_exc()
    
    def fontSizeChanged_(self, sender):
        """Update font size display when slider changes"""
        value = int(sender.integerValue())
        self.font_size_value.setStringValue_(str(value))
    
    def _get_color(self, key, default_rgb):
        """Get color from user defaults or use default"""
        # Check if color is already cached
        if key in self.cached_colors:
            return self.cached_colors[key]
        
        # Check if defaults exist
        r = self.defaults.floatForKey_(key + "_R")
        if r == 0.0 and self.defaults.objectForKey_(key + "_R") is None:
            r = default_rgb[0]
        
        g = self.defaults.floatForKey_(key + "_G")
        if g == 0.0 and self.defaults.objectForKey_(key + "_G") is None:
            g = default_rgb[1]
        
        b = self.defaults.floatForKey_(key + "_B")
        if b == 0.0 and self.defaults.objectForKey_(key + "_B") is None:
            b = default_rgb[2]
        
        # Create and cache the color
        color = NSColor.colorWithCalibratedRed_green_blue_alpha_(r, g, b, 1.0)
        self.cached_colors[key] = color
        return color
    
    def _save_color(self, key, color):
        """Save color to user defaults"""
        r, g, b, a = color.redComponent(), color.greenComponent(), color.blueComponent(), color.alphaComponent()
        self.defaults.setFloat_forKey_(r, key + "_R")
        self.defaults.setFloat_forKey_(g, key + "_G")
        self.defaults.setFloat_forKey_(b, key + "_B")
    
    def saveSettings_(self, sender):
        """Save all settings"""
        try:
            # Save colors - do this BEFORE closing window
            self._save_color("ProtectedHeaderColor", self.protected_header_color.color())
            self._save_color("ProtectedWindowBG", self.protected_window_bg.color())
            self._save_color("ProtectedTextBG", self.protected_text_bg.color())
            self._save_color("NormalHeaderColor", self.normal_header_color.color())
            self._save_color("NormalWindowBG", self.normal_window_bg.color())
            self._save_color("NormalTextBG", self.normal_text_bg.color())
            
            # Save font size
            font_size = int(self.font_size_slider.integerValue())
            self.defaults.setInteger_forKey_(font_size, "DefaultFontSize")
            
            # Synchronize
            self.defaults.synchronize()
            
            logger.info("Settings saved successfully")
            
            # Close window and clear references
            if self.window is not None:
                self.window.close()
                # Clear all UI references immediately
                self.protected_header_color = None
                self.protected_window_bg = None
                self.protected_text_bg = None
                self.normal_header_color = None
                self.normal_window_bg = None
                self.normal_text_bg = None
                self.font_size_slider = None
                self.font_size_value = None
                self.window = None
            
            # Apply settings after window is closed
            import threading
            def delayed_apply():
                import time
                time.sleep(0.15)
                try:
                    self.main_controller.apply_settings()
                    logger.info("Settings applied after window close")
                except Exception as e:
                    logger.error("Error applying settings: %s" % str(e))
            
            thread = threading.Thread(target=delayed_apply)
            thread.daemon = True
            thread.start()
            
        except Exception as e:
            logger.error("Error saving settings: %s" % str(e))
            import traceback
            traceback.print_exc()
    
    def cancel_(self, sender):
        """Close settings window without saving"""
        if self.window is not None:
            self.window.close()
            # Clear all UI references
            self.protected_header_color = None
            self.protected_window_bg = None
            self.protected_text_bg = None
            self.normal_header_color = None
            self.normal_window_bg = None
            self.normal_text_bg = None
            self.font_size_slider = None
            self.font_size_value = None
            self.window = None
    
    def resetToDefaults_(self, sender):
        """Reset all settings to default values"""
        # Reset colors
        self.protected_header_color.setColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.3, 0.6, 0.8, 1.0))
        self.protected_window_bg.setColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.5, 0.75, 0.9, 1.0))
        self.protected_text_bg.setColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.55, 0.8, 0.95, 1.0))
        self.normal_header_color.setColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.25, 0.25, 0.25, 1.0))
        self.normal_window_bg.setColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.3, 0.3, 0.3, 1.0))
        self.normal_text_bg.setColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.35, 0.35, 0.35, 1.0))
        
        # Reset font size
        self.font_size_slider.setIntegerValue_(11)
        self.font_size_value.setStringValue_("11")
        
        logger.info("Settings reset to defaults")
