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
            
            self.window.setTitle_("PrepPro Settings")
            self.window.setLevel_(NSFloatingWindowLevel)
            self.window.setReleasedWhenClosed_(False)
            
            self.settings_content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 600, 500))
            
            # Title
            self.settings_title = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 450, 560, 30))
            self.settings_title.setStringValue_("⚙️ Settings")
            self.settings_title.setBezeled_(False)
            self.settings_title.setDrawsBackground_(False)
            self.settings_title.setEditable_(False)
            self.settings_title.setFont_(NSFont.boldSystemFontOfSize_(20))
            
            # Section: Protected Mode Colors
            y_pos = 400
            self.section1_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 560, 25))
            self.section1_label.setStringValue_("Protected Mode Colors (Light Sky Blue)")
            self.section1_label.setBezeled_(False)
            self.section1_label.setDrawsBackground_(False)
            self.section1_label.setEditable_(False)
            self.section1_label.setFont_(NSFont.boldSystemFontOfSize_(14))
            
            # Header Color
            y_pos -= 40
            self.header_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 200, 20))
            self.header_label.setStringValue_("Header Color:")
            self.header_label.setBezeled_(False)
            self.header_label.setDrawsBackground_(False)
            self.header_label.setEditable_(False)
            
            self.protected_header_color = NSColorWell.alloc().initWithFrame_(NSMakeRect(250, y_pos - 5, 60, 30))
            self.protected_header_color.setColor_(self._get_color("ProtectedHeaderColor", (0.3, 0.6, 0.8)))
            
            # Window Background
            y_pos -= 40
            self.window_bg_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 200, 20))
            self.window_bg_label.setStringValue_("Window Background:")
            self.window_bg_label.setBezeled_(False)
            self.window_bg_label.setDrawsBackground_(False)
            self.window_bg_label.setEditable_(False)
            
            self.protected_window_bg = NSColorWell.alloc().initWithFrame_(NSMakeRect(250, y_pos - 5, 60, 30))
            self.protected_window_bg.setColor_(self._get_color("ProtectedWindowBG", (0.5, 0.75, 0.9)))
            
            # Text Background
            y_pos -= 40
            self.text_bg_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 200, 20))
            self.text_bg_label.setStringValue_("Text Background:")
            self.text_bg_label.setBezeled_(False)
            self.text_bg_label.setDrawsBackground_(False)
            self.text_bg_label.setEditable_(False)
            
            self.protected_text_bg = NSColorWell.alloc().initWithFrame_(NSMakeRect(250, y_pos - 5, 60, 30))
            self.protected_text_bg.setColor_(self._get_color("ProtectedTextBG", (0.55, 0.8, 0.95)))
            
            # Section: Normal Mode Colors
            y_pos -= 60
            self.section2_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 560, 25))
            self.section2_label.setStringValue_("Normal Mode Colors (Gray)")
            self.section2_label.setBezeled_(False)
            self.section2_label.setDrawsBackground_(False)
            self.section2_label.setEditable_(False)
            self.section2_label.setFont_(NSFont.boldSystemFontOfSize_(14))
            
            # Header Color
            y_pos -= 40
            self.normal_header_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 200, 20))
            self.normal_header_label.setStringValue_("Header Color:")
            self.normal_header_label.setBezeled_(False)
            self.normal_header_label.setDrawsBackground_(False)
            self.normal_header_label.setEditable_(False)
            
            self.normal_header_color = NSColorWell.alloc().initWithFrame_(NSMakeRect(250, y_pos - 5, 60, 30))
            self.normal_header_color.setColor_(self._get_color("NormalHeaderColor", (0.25, 0.25, 0.25)))
            
            # Window Background
            y_pos -= 40
            self.normal_window_bg_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 200, 20))
            self.normal_window_bg_label.setStringValue_("Window Background:")
            self.normal_window_bg_label.setBezeled_(False)
            self.normal_window_bg_label.setDrawsBackground_(False)
            self.normal_window_bg_label.setEditable_(False)
            
            self.normal_window_bg = NSColorWell.alloc().initWithFrame_(NSMakeRect(250, y_pos - 5, 60, 30))
            self.normal_window_bg.setColor_(self._get_color("NormalWindowBG", (0.3, 0.3, 0.3)))
            
            # Text Background
            y_pos -= 40
            self.normal_text_bg_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 200, 20))
            self.normal_text_bg_label.setStringValue_("Text Background:")
            self.normal_text_bg_label.setBezeled_(False)
            self.normal_text_bg_label.setDrawsBackground_(False)
            self.normal_text_bg_label.setEditable_(False)
            
            self.normal_text_bg = NSColorWell.alloc().initWithFrame_(NSMakeRect(250, y_pos - 5, 60, 30))
            self.normal_text_bg.setColor_(self._get_color("NormalTextBG", (0.35, 0.35, 0.35)))
            
            # Section: Text Settings
            y_pos -= 60
            self.section3_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 560, 25))
            self.section3_label.setStringValue_("Text Settings")
            self.section3_label.setBezeled_(False)
            self.section3_label.setDrawsBackground_(False)
            self.section3_label.setEditable_(False)
            self.section3_label.setFont_(NSFont.boldSystemFontOfSize_(14))
            
            # Default Font Size
            y_pos -= 40
            self.font_size_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 200, 20))
            self.font_size_label.setStringValue_("Default Font Size:")
            self.font_size_label.setBezeled_(False)
            self.font_size_label.setDrawsBackground_(False)
            self.font_size_label.setEditable_(False)
            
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
            self.cancel_button = NSButton.alloc().initWithFrame_(NSMakeRect(350, y_pos, 100, 32))
            self.cancel_button.setTitle_("Cancel")
            self.cancel_button.setBezelStyle_(NSBezelStyleRounded)
            self.cancel_button.setTarget_(self)
            self.cancel_button.setAction_("cancel:")
            
            self.save_button = NSButton.alloc().initWithFrame_(NSMakeRect(460, y_pos, 120, 32))
            self.save_button.setTitle_("Save & Apply")
            self.save_button.setBezelStyle_(NSBezelStyleRounded)
            self.save_button.setTarget_(self)
            self.save_button.setAction_("saveSettings:")
            self.save_button.setKeyEquivalent_("\\r")
            
            self.reset_button = NSButton.alloc().initWithFrame_(NSMakeRect(20, y_pos, 150, 32))
            self.reset_button.setTitle_("Reset to Defaults")
            self.reset_button.setBezelStyle_(NSBezelStyleRounded)
            self.reset_button.setTarget_(self)
            self.reset_button.setAction_("resetToDefaults:")
            
            # Add all to content view
            self.settings_content_view.addSubview_(self.settings_title)
            self.settings_content_view.addSubview_(self.section1_label)
            self.settings_content_view.addSubview_(self.header_label)
            self.settings_content_view.addSubview_(self.protected_header_color)
            self.settings_content_view.addSubview_(self.window_bg_label)
            self.settings_content_view.addSubview_(self.protected_window_bg)
            self.settings_content_view.addSubview_(self.text_bg_label)
            self.settings_content_view.addSubview_(self.protected_text_bg)
            self.settings_content_view.addSubview_(self.section2_label)
            self.settings_content_view.addSubview_(self.normal_header_label)
            self.settings_content_view.addSubview_(self.normal_header_color)
            self.settings_content_view.addSubview_(self.normal_window_bg_label)
            self.settings_content_view.addSubview_(self.normal_window_bg)
            self.settings_content_view.addSubview_(self.normal_text_bg_label)
            self.settings_content_view.addSubview_(self.normal_text_bg)
            self.settings_content_view.addSubview_(self.section3_label)
            self.settings_content_view.addSubview_(self.font_size_label)
            self.settings_content_view.addSubview_(self.font_size_slider)
            self.settings_content_view.addSubview_(self.font_size_value)
            self.settings_content_view.addSubview_(self.cancel_button)
            self.settings_content_view.addSubview_(self.save_button)
            self.settings_content_view.addSubview_(self.reset_button)
            
            self.window.setContentView_(self.settings_content_view)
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
