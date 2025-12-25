"""
Teleprompter Controller
Manages the teleprompter window with auto-scrolling text
"""

import logging
from AppKit import (
    NSWindow, NSView, NSTextView, NSScrollView, NSButton, NSSlider, NSTextField,
    NSMakeRect, NSFont, NSTitledWindowMask, NSClosableWindowMask,
    NSResizableWindowMask, NSMiniaturizableWindowMask, NSBackingStoreBuffered,
    NSFloatingWindowLevel, NSColor, NSBezelStyleRounded, NSTimer,
    NSViewWidthSizable, NSViewHeightSizable
)
from Foundation import NSObject
import objc

logger = logging.getLogger(__name__)


class TeleprompterController(NSObject):
    """Controller for teleprompter mode with auto-scrolling"""
    
    def initWithMainController_(self, main_controller):
        self = objc.super(TeleprompterController, self).init()
        if self is None:
            return None
        
        self.main_controller = main_controller
        self.window = None
        self.is_playing = False
        self.scroll_speed = 1.0  # pixels per timer tick
        self.timer = None
        self.is_mirrored = False
        return self
    
    def showTeleprompter_(self, sender):
        """Show the teleprompter window"""
        logger.info("Opening Teleprompter window")
        
        if self.window is not None:
            # Reload content from main window
            content = self.main_controller.text_view.string()
            self.text_view.setString_(content)
            self.window.makeKeyAndOrderFront_(None)
            return
        
        # Create window - fullscreen-ready
        frame = NSMakeRect(100, 100, 900, 700)
        style_mask = NSTitledWindowMask | NSClosableWindowMask | NSResizableWindowMask | NSMiniaturizableWindowMask
        
        self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            frame,
            style_mask,
            NSBackingStoreBuffered,
            False
        )
        
        self.window.setTitle_("Teleprompter Mode")
        self.window.setLevel_(NSFloatingWindowLevel)
        
        # Create content view
        content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 900, 700))
        content_view.setWantsLayer_(True)
        content_view.layer().setBackgroundColor_(NSColor.blackColor().CGColor())
        
        # Control panel at bottom (60px height)
        control_panel = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 900, 60))
        control_panel.setWantsLayer_(True)
        control_panel.layer().setBackgroundColor_(
            NSColor.colorWithCalibratedRed_green_blue_alpha_(0.2, 0.2, 0.2, 0.95).CGColor()
        )
        
        # Play/Pause button
        self.play_button = NSButton.alloc().initWithFrame_(NSMakeRect(20, 15, 80, 32))
        self.play_button.setTitle_("▶ Play")
        self.play_button.setBezelStyle_(NSBezelStyleRounded)
        self.play_button.setTarget_(self)
        self.play_button.setAction_("togglePlay:")
        
        # Stop/Reset button
        reset_button = NSButton.alloc().initWithFrame_(NSMakeRect(110, 15, 80, 32))
        reset_button.setTitle_("⏹ Reset")
        reset_button.setBezelStyle_(NSBezelStyleRounded)
        reset_button.setTarget_(self)
        reset_button.setAction_("resetPosition:")
        
        # Speed label
        speed_label = NSTextField.alloc().initWithFrame_(NSMakeRect(210, 25, 60, 20))
        speed_label.setStringValue_("Speed:")
        speed_label.setBezeled_(False)
        speed_label.setDrawsBackground_(False)
        speed_label.setEditable_(False)
        speed_label.setTextColor_(NSColor.whiteColor())
        
        # Speed slider (0.1 to 5.0)
        self.speed_slider = NSSlider.alloc().initWithFrame_(NSMakeRect(270, 20, 150, 25))
        self.speed_slider.setMinValue_(0.1)
        self.speed_slider.setMaxValue_(5.0)
        self.speed_slider.setDoubleValue_(1.0)
        self.speed_slider.setTarget_(self)
        self.speed_slider.setAction_("speedChanged:")
        
        # Font size label
        font_label = NSTextField.alloc().initWithFrame_(NSMakeRect(440, 25, 80, 20))
        font_label.setStringValue_("Font Size:")
        font_label.setBezeled_(False)
        font_label.setDrawsBackground_(False)
        font_label.setEditable_(False)
        font_label.setTextColor_(NSColor.whiteColor())
        
        # Font smaller button
        font_smaller = NSButton.alloc().initWithFrame_(NSMakeRect(520, 15, 40, 32))
        font_smaller.setTitle_("A-")
        font_smaller.setBezelStyle_(NSBezelStyleRounded)
        font_smaller.setTarget_(self)
        font_smaller.setAction_("decreaseFontSize:")
        
        # Font larger button
        font_larger = NSButton.alloc().initWithFrame_(NSMakeRect(565, 15, 40, 32))
        font_larger.setTitle_("A+")
        font_larger.setBezelStyle_(NSBezelStyleRounded)
        font_larger.setTarget_(self)
        font_larger.setAction_("increaseFontSize:")
        
        # Mirror toggle button
        self.mirror_button = NSButton.alloc().initWithFrame_(NSMakeRect(625, 15, 90, 32))
        self.mirror_button.setTitle_("🔄 Mirror")
        self.mirror_button.setBezelStyle_(NSBezelStyleRounded)
        self.mirror_button.setTarget_(self)
        self.mirror_button.setAction_("toggleMirror:")
        
        # Load content button
        load_button = NSButton.alloc().initWithFrame_(NSMakeRect(730, 15, 80, 32))
        load_button.setTitle_("Reload")
        load_button.setBezelStyle_(NSBezelStyleRounded)
        load_button.setTarget_(self)
        load_button.setAction_("loadContent:")
        
        # Close button
        close_button = NSButton.alloc().initWithFrame_(NSMakeRect(820, 15, 60, 32))
        close_button.setTitle_("Close")
        close_button.setBezelStyle_(NSBezelStyleRounded)
        close_button.setTarget_(self)
        close_button.setAction_("closeWindow:")
        
        # Add controls to panel
        control_panel.addSubview_(self.play_button)
        control_panel.addSubview_(reset_button)
        control_panel.addSubview_(speed_label)
        control_panel.addSubview_(self.speed_slider)
        control_panel.addSubview_(font_label)
        control_panel.addSubview_(font_smaller)
        control_panel.addSubview_(font_larger)
        control_panel.addSubview_(self.mirror_button)
        control_panel.addSubview_(load_button)
        control_panel.addSubview_(close_button)
        
        # Text display area (fills rest of window)
        self.scroll_view = NSScrollView.alloc().initWithFrame_(NSMakeRect(0, 60, 900, 640))
        self.scroll_view.setHasVerticalScroller_(False)  # Hide scrollbar for cleaner look
        self.scroll_view.setAutoresizingMask_(NSViewWidthSizable | NSViewHeightSizable)
        
        self.text_view = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, 900, 640))
        self.text_view.setFont_(NSFont.fontWithName_size_("Helvetica", 48))
        self.text_view.setTextColor_(NSColor.whiteColor())
        self.text_view.setBackgroundColor_(NSColor.blackColor())
        self.text_view.setEditable_(False)
        self.text_view.setSelectable_(False)
        self.text_view.setAlignment_(1)  # Center aligned
        
        # Load content from main window
        content = self.main_controller.text_view.string()
        self.text_view.setString_(content)
        
        self.scroll_view.setDocumentView_(self.text_view)
        
        # Add everything to content view
        content_view.addSubview_(self.scroll_view)
        content_view.addSubview_(control_panel)
        
        self.window.setContentView_(content_view)
        self.window.makeKeyAndOrderFront_(None)
        
        logger.info("✓ Teleprompter window displayed")
    
    def togglePlay_(self, sender):
        """Toggle play/pause"""
        if self.is_playing:
            self.pause()
        else:
            self.play()
    
    def play(self):
        """Start auto-scrolling"""
        self.is_playing = True
        self.play_button.setTitle_("⏸ Pause")
        
        # Create timer that fires every 0.03 seconds (approximately 30 FPS)
        self.timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            0.03, self, "scrollStep:", None, True
        )
        logger.info("Teleprompter playing")
    
    def pause(self):
        """Pause auto-scrolling"""
        self.is_playing = False
        self.play_button.setTitle_("▶ Play")
        
        if self.timer:
            self.timer.invalidate()
            self.timer = None
        logger.info("Teleprompter paused")
    
    def scrollStep_(self, timer):
        """Execute one scroll step"""
        # Get current scroll position
        clip_view = self.scroll_view.contentView()
        bounds = clip_view.bounds()
        
        # Calculate new position
        new_y = bounds.origin.y + self.scroll_speed
        
        # Get document height
        doc_view = self.scroll_view.documentView()
        doc_height = doc_view.frame().size.height
        visible_height = self.scroll_view.frame().size.height
        
        # Check if we've reached the end
        if new_y + visible_height >= doc_height:
            # Auto-pause at end
            self.pause()
            return
        
        # Scroll to new position
        new_point = bounds.origin
        new_point.y = new_y
        clip_view.scrollToPoint_(new_point)
        self.scroll_view.reflectScrolledClipView_(clip_view)
    
    def resetPosition_(self, sender):
        """Reset scroll to top"""
        clip_view = self.scroll_view.contentView()
        bounds = clip_view.bounds()
        bounds.origin.y = 0
        clip_view.scrollToPoint_(bounds.origin)
        self.scroll_view.reflectScrolledClipView_(clip_view)
        
        # Pause if playing
        if self.is_playing:
            self.pause()
        
        logger.info("Teleprompter reset to top")
    
    def speedChanged_(self, sender):
        """Update scroll speed from slider"""
        self.scroll_speed = sender.doubleValue()
        logger.info("Speed changed to: %.2f" % self.scroll_speed)
    
    def increaseFontSize_(self, sender):
        """Increase text font size"""
        current_font = self.text_view.font()
        current_size = current_font.pointSize()
        new_size = min(current_size + 4, 120)  # Max 120pt
        
        self.text_view.setFont_(NSFont.fontWithName_size_("Helvetica", new_size))
        logger.info("Font size increased to: %.1f" % new_size)
    
    def decreaseFontSize_(self, sender):
        """Decrease text font size"""
        current_font = self.text_view.font()
        current_size = current_font.pointSize()
        new_size = max(current_size - 4, 24)  # Min 24pt
        
        self.text_view.setFont_(NSFont.fontWithName_size_("Helvetica", new_size))
        logger.info("Font size decreased to: %.1f" % new_size)
    
    def toggleMirror_(self, sender):
        """Toggle horizontal mirror/flip"""
        self.is_mirrored = not self.is_mirrored
        
        if self.is_mirrored:
            # Apply transform to flip horizontally
            self.text_view.layer().setTransform_(
                self.text_view.layer().transform().scale(-1, 1, 1)
            )
            self.mirror_button.setTitle_("🔄 Normal")
        else:
            # Reset transform
            self.text_view.layer().setTransform_(
                self.text_view.layer().transform().scale(-1, 1, 1)
            )
            self.mirror_button.setTitle_("🔄 Mirror")
        
        logger.info("Mirror mode: %s" % ("ON" if self.is_mirrored else "OFF"))
    
    def loadContent_(self, sender):
        """Reload content from main window"""
        content = self.main_controller.text_view.string()
        self.text_view.setString_(content)
        self.resetPosition_(sender)
        logger.info("Content reloaded from main window")
    
    def closeWindow_(self, sender):
        """Close the teleprompter window"""
        # Stop scrolling if active
        if self.is_playing:
            self.pause()
        
        if self.window is not None:
            self.window.orderOut_(None)
            self.window = None
        
        logger.info("Teleprompter window closed")
