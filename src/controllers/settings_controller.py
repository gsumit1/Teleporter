"""
Settings Controller
Manages user preferences and settings
"""

import logging
from AppKit import (
    NSWindow, NSView, NSTextField, NSButton, NSColorWell, NSSlider,
    NSMakeRect, NSFont, NSTitledWindowMask, NSClosableWindowMask,
    NSMiniaturizableWindowMask, NSBackingStoreBuffered, NSFloatingWindowLevel,
    NSBezelStyleRounded, NSColor, NSPopUpButton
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
            
            # Create window - sized to fit all settings without truncation
            frame = NSMakeRect(200, 100, 650, 880)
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
            
            self.settings_content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 650, 880))
            
            # Title
            self.settings_title = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 830, 610, 30))
            self.settings_title.setStringValue_("⚙️ Settings")
            self.settings_title.setBezeled_(False)
            self.settings_title.setDrawsBackground_(False)
            self.settings_title.setEditable_(False)
            self.settings_title.setFont_(NSFont.boldSystemFontOfSize_(20))
            
            # Section: Protected Mode Colors
            y_pos = 780
            self.section1_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 610, 25))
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
            self.section2_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 610, 25))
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
            self.section3_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 610, 25))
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
            
            # Section: Interview Assistant - Protected Mode Colors
            y_pos -= 60
            self.section4_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 610, 25))
            self.section4_label.setStringValue_("Interview Assistant - Protected Mode (Hidden)")
            self.section4_label.setBezeled_(False)
            self.section4_label.setDrawsBackground_(False)
            self.section4_label.setEditable_(False)
            self.section4_label.setFont_(NSFont.boldSystemFontOfSize_(14))
            
            # Row 1: Window Background + Panel Background
            y_pos -= 35
            self.ia_prot_window_bg_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 140, 20))
            self.ia_prot_window_bg_label.setStringValue_("Window Background:")
            self.ia_prot_window_bg_label.setBezeled_(False)
            self.ia_prot_window_bg_label.setDrawsBackground_(False)
            self.ia_prot_window_bg_label.setEditable_(False)
            
            self.ia_prot_window_bg = NSColorWell.alloc().initWithFrame_(NSMakeRect(190, y_pos - 5, 50, 26))
            self.ia_prot_window_bg.setColor_(self._get_color("IAProtWindowBG", (0.08, 0.12, 0.08)))
            
            self.ia_prot_panel_bg_label = NSTextField.alloc().initWithFrame_(NSMakeRect(290, y_pos, 140, 20))
            self.ia_prot_panel_bg_label.setStringValue_("Panel Background:")
            self.ia_prot_panel_bg_label.setBezeled_(False)
            self.ia_prot_panel_bg_label.setDrawsBackground_(False)
            self.ia_prot_panel_bg_label.setEditable_(False)
            
            self.ia_prot_panel_bg = NSColorWell.alloc().initWithFrame_(NSMakeRect(440, y_pos - 5, 50, 26))
            self.ia_prot_panel_bg.setColor_(self._get_color("IAProtPanelBG", (0.05, 0.08, 0.05)))
            
            # Row 2: Text Color + Header Color
            y_pos -= 35
            self.ia_prot_text_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 140, 20))
            self.ia_prot_text_label.setStringValue_("Text Color:")
            self.ia_prot_text_label.setBezeled_(False)
            self.ia_prot_text_label.setDrawsBackground_(False)
            self.ia_prot_text_label.setEditable_(False)
            
            self.ia_prot_text_color = NSColorWell.alloc().initWithFrame_(NSMakeRect(190, y_pos - 5, 50, 26))
            self.ia_prot_text_color.setColor_(self._get_color("IAProtTextColor", (0.8, 0.9, 0.8)))
            
            self.ia_prot_header_label = NSTextField.alloc().initWithFrame_(NSMakeRect(290, y_pos, 140, 20))
            self.ia_prot_header_label.setStringValue_("Header Color:")
            self.ia_prot_header_label.setBezeled_(False)
            self.ia_prot_header_label.setDrawsBackground_(False)
            self.ia_prot_header_label.setEditable_(False)
            
            self.ia_prot_header_color = NSColorWell.alloc().initWithFrame_(NSMakeRect(440, y_pos - 5, 50, 26))
            self.ia_prot_header_color.setColor_(self._get_color("IAProtHeaderColor", (0.7, 0.9, 0.7)))
            
            # Section: Interview Assistant - Normal Mode Colors
            y_pos -= 50
            self.section5_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 610, 25))
            self.section5_label.setStringValue_("Interview Assistant - Normal Mode (Visible)")
            self.section5_label.setBezeled_(False)
            self.section5_label.setDrawsBackground_(False)
            self.section5_label.setEditable_(False)
            self.section5_label.setFont_(NSFont.boldSystemFontOfSize_(14))
            
            # Row 1: Window Background + Panel Background
            y_pos -= 35
            self.ia_norm_window_bg_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 140, 20))
            self.ia_norm_window_bg_label.setStringValue_("Window Background:")
            self.ia_norm_window_bg_label.setBezeled_(False)
            self.ia_norm_window_bg_label.setDrawsBackground_(False)
            self.ia_norm_window_bg_label.setEditable_(False)
            
            self.ia_norm_window_bg = NSColorWell.alloc().initWithFrame_(NSMakeRect(190, y_pos - 5, 50, 26))
            self.ia_norm_window_bg.setColor_(self._get_color("IANormWindowBG", (0.15, 0.15, 0.16)))
            
            self.ia_norm_panel_bg_label = NSTextField.alloc().initWithFrame_(NSMakeRect(290, y_pos, 140, 20))
            self.ia_norm_panel_bg_label.setStringValue_("Panel Background:")
            self.ia_norm_panel_bg_label.setBezeled_(False)
            self.ia_norm_panel_bg_label.setDrawsBackground_(False)
            self.ia_norm_panel_bg_label.setEditable_(False)
            
            self.ia_norm_panel_bg = NSColorWell.alloc().initWithFrame_(NSMakeRect(440, y_pos - 5, 50, 26))
            self.ia_norm_panel_bg.setColor_(self._get_color("IANormPanelBG", (0.12, 0.12, 0.13)))
            
            # Row 2: Text Color + Header Color
            y_pos -= 35
            self.ia_norm_text_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 140, 20))
            self.ia_norm_text_label.setStringValue_("Text Color:")
            self.ia_norm_text_label.setBezeled_(False)
            self.ia_norm_text_label.setDrawsBackground_(False)
            self.ia_norm_text_label.setEditable_(False)
            
            self.ia_norm_text_color = NSColorWell.alloc().initWithFrame_(NSMakeRect(190, y_pos - 5, 50, 26))
            self.ia_norm_text_color.setColor_(self._get_color("IANormTextColor", (0.85, 0.85, 0.88)))
            
            self.ia_norm_header_label = NSTextField.alloc().initWithFrame_(NSMakeRect(290, y_pos, 140, 20))
            self.ia_norm_header_label.setStringValue_("Header Color:")
            self.ia_norm_header_label.setBezeled_(False)
            self.ia_norm_header_label.setDrawsBackground_(False)
            self.ia_norm_header_label.setEditable_(False)
            
            self.ia_norm_header_color = NSColorWell.alloc().initWithFrame_(NSMakeRect(440, y_pos - 5, 50, 26))
            self.ia_norm_header_color.setColor_(self._get_color("IANormHeaderColor", (0.85, 0.85, 0.88)))
            
            # Section: Audio Settings
            y_pos -= 50
            self.section6_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, y_pos, 610, 25))
            self.section6_label.setStringValue_("Audio Input Device (for Interview Assistant)")
            self.section6_label.setBezeled_(False)
            self.section6_label.setDrawsBackground_(False)
            self.section6_label.setEditable_(False)
            self.section6_label.setFont_(NSFont.boldSystemFontOfSize_(14))
            
            # Audio Device Dropdown
            y_pos -= 35
            self.audio_device_label = NSTextField.alloc().initWithFrame_(NSMakeRect(40, y_pos, 140, 20))
            self.audio_device_label.setStringValue_("Audio Device:")
            self.audio_device_label.setBezeled_(False)
            self.audio_device_label.setDrawsBackground_(False)
            self.audio_device_label.setEditable_(False)
            
            self.audio_device_popup = NSPopUpButton.alloc().initWithFrame_(NSMakeRect(180, y_pos - 3, 430, 26))
            self._populate_audio_devices()
            
            # Buttons
            y_pos = 20
            self.cancel_button = NSButton.alloc().initWithFrame_(NSMakeRect(370, y_pos, 100, 32))
            self.cancel_button.setTitle_("Cancel")
            self.cancel_button.setBezelStyle_(NSBezelStyleRounded)
            self.cancel_button.setTarget_(self)
            self.cancel_button.setAction_("cancel:")
            
            self.save_button = NSButton.alloc().initWithFrame_(NSMakeRect(490, y_pos, 120, 32))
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
            # Interview Assistant Protected Mode colors
            self.settings_content_view.addSubview_(self.section4_label)
            self.settings_content_view.addSubview_(self.ia_prot_window_bg_label)
            self.settings_content_view.addSubview_(self.ia_prot_window_bg)
            self.settings_content_view.addSubview_(self.ia_prot_panel_bg_label)
            self.settings_content_view.addSubview_(self.ia_prot_panel_bg)
            self.settings_content_view.addSubview_(self.ia_prot_text_label)
            self.settings_content_view.addSubview_(self.ia_prot_text_color)
            self.settings_content_view.addSubview_(self.ia_prot_header_label)
            self.settings_content_view.addSubview_(self.ia_prot_header_color)
            # Interview Assistant Normal Mode colors
            self.settings_content_view.addSubview_(self.section5_label)
            self.settings_content_view.addSubview_(self.ia_norm_window_bg_label)
            self.settings_content_view.addSubview_(self.ia_norm_window_bg)
            self.settings_content_view.addSubview_(self.ia_norm_panel_bg_label)
            self.settings_content_view.addSubview_(self.ia_norm_panel_bg)
            self.settings_content_view.addSubview_(self.ia_norm_text_label)
            self.settings_content_view.addSubview_(self.ia_norm_text_color)
            self.settings_content_view.addSubview_(self.ia_norm_header_label)
            self.settings_content_view.addSubview_(self.ia_norm_header_color)
            # Audio Device settings
            self.settings_content_view.addSubview_(self.section6_label)
            self.settings_content_view.addSubview_(self.audio_device_label)
            self.settings_content_view.addSubview_(self.audio_device_popup)
            # Buttons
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
    
    def _populate_audio_devices(self):
        """Populate the audio device dropdown"""
        try:
            from src.services.audio_capture_service import AudioCaptureService
            devices = AudioCaptureService.get_available_devices()
            
            self.audio_device_popup.removeAllItems()
            self.audio_device_popup.addItemWithTitle_("System Default")
            
            # Store device indices for later
            self.audio_device_indices = [None]  # None = default
            
            for device_index, device_name in devices:
                self.audio_device_popup.addItemWithTitle_(device_name)
                self.audio_device_indices.append(device_index)
            
            # Select saved device
            saved_device = self.defaults.integerForKey_("AudioInputDevice")
            if saved_device and self.defaults.objectForKey_("AudioInputDevice"):
                # Find matching index in our list
                for i, idx in enumerate(self.audio_device_indices):
                    if idx == saved_device:
                        self.audio_device_popup.selectItemAtIndex_(i)
                        break
            else:
                self.audio_device_popup.selectItemAtIndex_(0)
                
        except Exception as e:
            logger.error(f"Error populating audio devices: {e}")
            self.audio_device_popup.removeAllItems()
            self.audio_device_popup.addItemWithTitle_("System Default")
            self.audio_device_indices = [None]
    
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
            
            # Save Interview Assistant Protected Mode colors
            self._save_color("IAProtWindowBG", self.ia_prot_window_bg.color())
            self._save_color("IAProtPanelBG", self.ia_prot_panel_bg.color())
            self._save_color("IAProtTextColor", self.ia_prot_text_color.color())
            self._save_color("IAProtHeaderColor", self.ia_prot_header_color.color())
            
            # Save Interview Assistant Normal Mode colors
            self._save_color("IANormWindowBG", self.ia_norm_window_bg.color())
            self._save_color("IANormPanelBG", self.ia_norm_panel_bg.color())
            self._save_color("IANormTextColor", self.ia_norm_text_color.color())
            self._save_color("IANormHeaderColor", self.ia_norm_header_color.color())
            
            # Save font size
            font_size = int(self.font_size_slider.integerValue())
            self.defaults.setInteger_forKey_(font_size, "DefaultFontSize")
            
            # Save audio device
            selected_index = self.audio_device_popup.indexOfSelectedItem()
            if hasattr(self, 'audio_device_indices') and selected_index < len(self.audio_device_indices):
                device_index = self.audio_device_indices[selected_index]
                if device_index is not None:
                    self.defaults.setInteger_forKey_(device_index, "AudioInputDevice")
                else:
                    self.defaults.removeObjectForKey_("AudioInputDevice")
            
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
                self.ia_prot_window_bg = None
                self.ia_prot_panel_bg = None
                self.ia_prot_text_color = None
                self.ia_prot_header_color = None
                self.ia_norm_window_bg = None
                self.ia_norm_panel_bg = None
                self.ia_norm_text_color = None
                self.ia_norm_header_color = None
                self.font_size_slider = None
                self.font_size_value = None
                self.audio_device_popup = None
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
            self.ia_prot_window_bg = None
            self.ia_prot_panel_bg = None
            self.ia_prot_text_color = None
            self.ia_prot_header_color = None
            self.ia_norm_window_bg = None
            self.ia_norm_panel_bg = None
            self.ia_norm_text_color = None
            self.ia_norm_header_color = None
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
        
        # Reset Interview Assistant Protected Mode colors
        self.ia_prot_window_bg.setColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.08, 0.12, 0.08, 1.0))
        self.ia_prot_panel_bg.setColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.05, 0.08, 0.05, 1.0))
        self.ia_prot_text_color.setColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.8, 0.9, 0.8, 1.0))
        self.ia_prot_header_color.setColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.7, 0.9, 0.7, 1.0))
        
        # Reset Interview Assistant Normal Mode colors
        self.ia_norm_window_bg.setColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.15, 0.15, 0.16, 1.0))
        self.ia_norm_panel_bg.setColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.12, 0.12, 0.13, 1.0))
        self.ia_norm_text_color.setColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.85, 0.85, 0.88, 1.0))
        self.ia_norm_header_color.setColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.85, 0.85, 0.88, 1.0))
        
        # Reset font size
        self.font_size_slider.setIntegerValue_(11)
        self.font_size_value.setStringValue_("11")
        
        logger.info("Settings reset to defaults")
