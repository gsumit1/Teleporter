"""
Content List Controller
Manages the window for browsing and selecting saved content
"""

import logging
from AppKit import (
    NSWindow, NSView, NSTextField, NSTextView, NSScrollView, NSButton,
    NSMakeRect, NSMakeSize, NSFont, NSTitledWindowMask, NSClosableWindowMask,
    NSResizableWindowMask, NSMiniaturizableWindowMask, NSBackingStoreBuffered,
    NSFloatingWindowLevel, NSNormalWindowLevel, NSTextFieldSquareBezel, NSBezelStyleRounded,
    NSColor, NSSegmentedControl, NSSegmentStyleTexturedRounded,
    NSWindowSharingNone, NSWindowSharingReadOnly,
    NSViewWidthSizable, NSViewHeightSizable, NSViewMinYMargin, NSViewMaxYMargin,
    NSViewMinXMargin, NSViewMaxXMargin,
    NSSlider, NSTimer
)
from Foundation import NSObject, NSAffineTransform
import objc
from ..constants import (
    PROTECTED_WINDOW_BG, NORMAL_WINDOW_BG,
    PROTECTED_TEXT_BG, NORMAL_TEXT_BG
)

logger = logging.getLogger(__name__)


class ContentListController(NSObject):
    """Controller for browsing and selecting saved content"""
    
    def initWithMainController_(self, main_controller):
        self = objc.super(ContentListController, self).init()
        if self is None:
            return None
        
        self.main_controller = main_controller
        self.window = None
        self.manage_window = None  # Window for managing all entries
        # Cache color objects to prevent memory issues
        self.cached_colors = {}
        self.table_data = []
        self.manage_table_data = []  # Data for manage content table
        self.current_page = 0
        self.tabs_per_page = 5
        self.is_playing = False
        self.scroll_speed = 1.0
        self.timer = None
        self.current_font_size = 15
        self.window_alpha = 1.0  # Default fully opaque
        # Presentation mode
        self.is_presentation_mode = False
        self.normal_font_size = 15
        self.presentation_font_size = 36
        # Mirror mode for external camera setups
        self.is_mirror_mode = False
        # Timer functionality
        self.timer_duration = 0  # Duration in seconds
        self.timer_elapsed = 0  # Elapsed time in seconds
        self.timer_start_time = None
        # Focus bar functionality
        self.focus_bar_enabled = False
        self.focus_bar_height = 100  # Height of the clear reading area in pixels
        self.focus_bar_opacity = 0.7  # Opacity of dimmed areas
        self.top_overlay = None
        self.bottom_overlay = None
        return self
    
    def showContentList_(self, sender):
        """Show the content list window"""
        logger.info("=== OPENING BROWSE CONTENT WINDOW ===")
        try:
            # Always recreate window to show latest content
            logger.info("Creating new Browse Content window...")
            # Create window
            frame = NSMakeRect(100, 100, 750, 550)
            style_mask = NSTitledWindowMask | NSClosableWindowMask | NSResizableWindowMask | NSMiniaturizableWindowMask
            
            logger.info("Allocating window...")
            self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
                frame,
                style_mask,
                NSBackingStoreBuffered,
                False
            )
            self.window.setReleasedWhenClosed_(False)  # Prevent premature release
            
            logger.info("Setting window properties...")
            self.window.setTitle_("Browse Content")
            self.window.setLevel_(NSNormalWindowLevel)
            
            # Create content view
            logger.info("Creating content view...")
            self.content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 750, 550))
            
            # Create segmented control for tabs (will be populated in refresh_list)
            logger.info("Creating tab bar...")
            self.tab_bar = NSSegmentedControl.alloc().initWithFrame_(NSMakeRect(110, 510, 530, 30))
            self.tab_bar.setSegmentStyle_(NSSegmentStyleTexturedRounded)
            self.tab_bar.setTarget_(self)
            self.tab_bar.setAction_("tabChanged:")
            self.tab_bar.setAutoresizingMask_(NSViewWidthSizable | NSViewMinYMargin)
            
            # Previous button
            self.prev_button = NSButton.alloc().initWithFrame_(NSMakeRect(20, 510, 80, 30))
            self.prev_button.setTitle_("◀ Prev")
            self.prev_button.setBezelStyle_(NSBezelStyleRounded)
            self.prev_button.setTarget_(self)
            self.prev_button.setAction_("previousPage:")
            self.prev_button.setAutoresizingMask_(NSViewMinYMargin)
            
            # Next button
            self.next_button = NSButton.alloc().initWithFrame_(NSMakeRect(650, 510, 80, 30))
            self.next_button.setTitle_("Next ▶")
            self.next_button.setBezelStyle_(NSBezelStyleRounded)
            self.next_button.setTarget_(self)
            self.next_button.setAction_("nextPage:")
            self.next_button.setAutoresizingMask_(NSViewMinYMargin | NSViewMaxXMargin)
            
            # Create content display area
            logger.info("Creating content area...")
            self.content_scroll = NSScrollView.alloc().initWithFrame_(NSMakeRect(20, 90, 710, 410))
            self.content_scroll.setHasVerticalScroller_(True)
            self.content_scroll.setBorderType_(NSTextFieldSquareBezel)
            self.content_scroll.setAutoresizingMask_(NSViewWidthSizable | NSViewHeightSizable)
            
            self.content_text = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, 710, 390))
            self.content_text.setFont_(NSFont.systemFontOfSize_(self.current_font_size))
            self.content_text.setEditable_(False)
            self.content_text.setSelectable_(True)
            self.content_text.setAutoresizingMask_(NSViewWidthSizable)
            # Enable text wrapping
            self.content_text.setHorizontallyResizable_(False)
            self.content_text.setVerticallyResizable_(True)
            self.content_text.textContainer().setWidthTracksTextView_(True)
            self.content_text.textContainer().setContainerSize_(NSMakeSize(710, 10000000))
            self.content_scroll.setDocumentView_(self.content_text)
            
            # Create focus bar overlays (initially hidden)
            logger.info("Creating focus bar overlays...")
            scroll_frame = self.content_scroll.frame()
            
            # Top overlay (dims text above focus area)
            self.top_overlay = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, scroll_frame.size.width, 0))
            self.top_overlay.setWantsLayer_(True)
            from Quartz import CGColorCreateGenericRGB
            self.top_overlay.layer().setBackgroundColor_(CGColorCreateGenericRGB(0.0, 0.0, 0.0, self.focus_bar_opacity))
            self.top_overlay.setHidden_(True)
            self.content_scroll.addSubview_(self.top_overlay)
            
            # Bottom overlay (dims text below focus area)
            self.bottom_overlay = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, scroll_frame.size.width, 0))
            self.bottom_overlay.setWantsLayer_(True)
            self.bottom_overlay.layer().setBackgroundColor_(CGColorCreateGenericRGB(0.0, 0.0, 0.0, self.focus_bar_opacity))
            self.bottom_overlay.setHidden_(True)
            self.content_scroll.addSubview_(self.bottom_overlay)
            
            logger.info("Creating timer controls...")
            # Timer controls row at bottom
            self.timer_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 60, 50, 20))
            self.timer_label.setStringValue_("Timer:")
            self.timer_label.setBezeled_(False)
            self.timer_label.setDrawsBackground_(False)
            self.timer_label.setEditable_(False)
            self.timer_label.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            self.timer_input = NSTextField.alloc().initWithFrame_(NSMakeRect(70, 61, 40, 22))
            self.timer_input.setPlaceholderString_("min")
            self.timer_input.setAlignment_(1)  # Center align
            self.timer_input.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            self.timer_set_button = NSButton.alloc().initWithFrame_(NSMakeRect(115, 58, 45, 32))
            self.timer_set_button.setTitle_("Set")
            self.timer_set_button.setBezelStyle_(NSBezelStyleRounded)
            self.timer_set_button.setTarget_(self)
            self.timer_set_button.setAction_("setTimer:")
            self.timer_set_button.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            # Timer display label
            self.timer_display = NSTextField.alloc().initWithFrame_(NSMakeRect(165, 60, 80, 20))
            self.timer_display.setStringValue_("--:--")
            self.timer_display.setBezeled_(False)
            self.timer_display.setDrawsBackground_(False)
            self.timer_display.setEditable_(False)
            self.timer_display.setAlignment_(1)  # Center align
            self.timer_display.setFont_(NSFont.boldSystemFontOfSize_(14))
            self.timer_display.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            # Progress bar (using NSView with custom drawing)
            self.progress_container = NSView.alloc().initWithFrame_(NSMakeRect(250, 60, 200, 20))
            self.progress_container.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            # Progress bar background
            self.progress_bg = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 200, 20))
            self.progress_bg.setWantsLayer_(True)
            self.progress_bg.layer().setBackgroundColor_(CGColorCreateGenericRGB(0.2, 0.2, 0.2, 1.0))
            self.progress_bg.layer().setCornerRadius_(4.0)
            self.progress_container.addSubview_(self.progress_bg)
            
            # Progress bar fill
            self.progress_fill = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 0, 20))
            self.progress_fill.setWantsLayer_(True)
            self.progress_fill.layer().setBackgroundColor_(CGColorCreateGenericRGB(0.2, 0.8, 0.2, 1.0))
            self.progress_fill.layer().setCornerRadius_(4.0)
            self.progress_container.addSubview_(self.progress_fill)
            
            logger.info("Creating teleprompter controls...")
            # All controls in single row at y=15
            # Play/Pause button
            self.play_button = NSButton.alloc().initWithFrame_(NSMakeRect(20, 15, 60, 32))
            self.play_button.setTitle_("▶")
            self.play_button.setBezelStyle_(NSBezelStyleRounded)
            self.play_button.setTarget_(self)
            self.play_button.setAction_("togglePlay:")
            self.play_button.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            # Reset button
            self.reset_button = NSButton.alloc().initWithFrame_(NSMakeRect(85, 15, 60, 32))
            self.reset_button.setTitle_("⏹")
            self.reset_button.setBezelStyle_(NSBezelStyleRounded)
            self.reset_button.setTarget_(self)
            self.reset_button.setAction_("resetPosition:")
            self.reset_button.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            # Speed label
            self.speed_label = NSTextField.alloc().initWithFrame_(NSMakeRect(155, 20, 40, 20))
            self.speed_label.setStringValue_("Spd:")
            self.speed_label.setBezeled_(False)
            self.speed_label.setDrawsBackground_(False)
            self.speed_label.setEditable_(False)
            self.speed_label.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            # Speed slider
            self.speed_slider = NSSlider.alloc().initWithFrame_(NSMakeRect(195, 18, 80, 25))
            self.speed_slider.setMinValue_(0.1)
            self.speed_slider.setMaxValue_(5.0)
            self.speed_slider.setDoubleValue_(1.0)
            self.speed_slider.setTarget_(self)
            self.speed_slider.setAction_("speedChanged:")
            self.speed_slider.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            # Font size controls
            self.font_label = NSTextField.alloc().initWithFrame_(NSMakeRect(285, 20, 35, 20))
            self.font_label.setStringValue_("Font:")
            self.font_label.setBezeled_(False)
            self.font_label.setDrawsBackground_(False)
            self.font_label.setEditable_(False)
            self.font_label.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            self.font_smaller = NSButton.alloc().initWithFrame_(NSMakeRect(320, 15, 35, 32))
            self.font_smaller.setTitle_("A-")
            self.font_smaller.setBezelStyle_(NSBezelStyleRounded)
            self.font_smaller.setTarget_(self)
            self.font_smaller.setAction_("decreaseFontSize:")
            self.font_smaller.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            self.font_larger = NSButton.alloc().initWithFrame_(NSMakeRect(360, 15, 35, 32))
            self.font_larger.setTitle_("A+")
            self.font_larger.setBezelStyle_(NSBezelStyleRounded)
            self.font_larger.setTarget_(self)
            self.font_larger.setAction_("increaseFontSize:")
            self.font_larger.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            # Transparency controls
            self.transparency_label = NSTextField.alloc().initWithFrame_(NSMakeRect(405, 20, 40, 20))
            self.transparency_label.setStringValue_("Alpha:")
            self.transparency_label.setBezeled_(False)
            self.transparency_label.setDrawsBackground_(False)
            self.transparency_label.setEditable_(False)
            self.transparency_label.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            self.transparency_slider = NSSlider.alloc().initWithFrame_(NSMakeRect(445, 18, 70, 25))
            self.transparency_slider.setMinValue_(0.3)  # Min 30% opacity
            self.transparency_slider.setMaxValue_(1.0)  # Max 100% opacity
            self.transparency_slider.setDoubleValue_(1.0)
            self.transparency_slider.setTarget_(self)
            self.transparency_slider.setAction_("transparencyChanged:")
            self.transparency_slider.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            # Presentation Mode toggle button (after Alpha)
            self.presentation_button = NSButton.alloc().initWithFrame_(NSMakeRect(525, 15, 50, 32))
            self.presentation_button.setTitle_("□")
            self.presentation_button.setFont_(NSFont.systemFontOfSize_(16))
            self.presentation_button.setBezelStyle_(NSBezelStyleRounded)
            self.presentation_button.setAlignment_(1)  # Center align
            self.presentation_button.cell().setAlignment_(1)  # Center align cell
            self.presentation_button.setImagePosition_(0)  # NSNoImage - text only, centered
            self.presentation_button.setTarget_(self)
            self.presentation_button.setAction_("togglePresentationMode:")
            self.presentation_button.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            # Mirror Mode toggle button (after Presentation)
            self.mirror_button = NSButton.alloc().initWithFrame_(NSMakeRect(585, 15, 50, 32))
            self.mirror_button.setTitle_("⟷")
            self.mirror_button.setFont_(NSFont.systemFontOfSize_(18))
            self.mirror_button.setBezelStyle_(NSBezelStyleRounded)
            self.mirror_button.setAlignment_(1)  # Center align
            self.mirror_button.cell().setAlignment_(1)  # Center align cell
            self.mirror_button.setImagePosition_(0)  # NSNoImage - text only, centered
            self.mirror_button.setTarget_(self)
            self.mirror_button.setAction_("toggleMirrorMode:")
            self.mirror_button.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            # Refresh button (top right corner)
            self.refresh_button = NSButton.alloc().initWithFrame_(NSMakeRect(645, 15, 50, 32))
            self.refresh_button.setTitle_("↻")
            self.refresh_button.setBezelStyle_(NSBezelStyleRounded)
            self.refresh_button.setTarget_(self)
            self.refresh_button.setAction_("refreshList:")
            self.refresh_button.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxYMargin)
            
            logger.info("Creating mode toggle buttons (row 2)...")
            # Focus Bar controls (row 2, right side)
            self.focus_toggle_label = NSTextField.alloc().initWithFrame_(NSMakeRect(585, 60, 45, 20))
            self.focus_toggle_label.setStringValue_("Focus:")
            self.focus_toggle_label.setBezeled_(False)
            self.focus_toggle_label.setDrawsBackground_(False)
            self.focus_toggle_label.setEditable_(False)
            self.focus_toggle_label.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxYMargin)
            
            self.focus_toggle_button = NSButton.alloc().initWithFrame_(NSMakeRect(630, 58, 50, 32))
            self.focus_toggle_button.setTitle_("OFF")
            self.focus_toggle_button.setBezelStyle_(NSBezelStyleRounded)
            self.focus_toggle_button.setTarget_(self)
            self.focus_toggle_button.setAction_("toggleFocusBar:")
            self.focus_toggle_button.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxYMargin)
            
            # Focus bar width slider (row 2, after progress bar)
            self.focus_width_label = NSTextField.alloc().initWithFrame_(NSMakeRect(460, 60, 35, 20))
            self.focus_width_label.setStringValue_("Size:")
            self.focus_width_label.setBezeled_(False)
            self.focus_width_label.setDrawsBackground_(False)
            self.focus_width_label.setEditable_(False)
            self.focus_width_label.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            self.focus_width_slider = NSSlider.alloc().initWithFrame_(NSMakeRect(495, 58, 80, 25))
            self.focus_width_slider.setMinValue_(50)  # Min 50px focus height
            self.focus_width_slider.setMaxValue_(300)  # Max 300px focus height
            self.focus_width_slider.setDoubleValue_(100)
            self.focus_width_slider.setTarget_(self)
            self.focus_width_slider.setAction_("focusWidthChanged:")
            self.focus_width_slider.setAutoresizingMask_(NSViewWidthSizable | NSViewMaxYMargin)
            
            logger.info("Adding all subviews to content view...")
            # Add all to content view
            self.content_view.addSubview_(self.prev_button)
            self.content_view.addSubview_(self.tab_bar)
            self.content_view.addSubview_(self.next_button)
            self.content_view.addSubview_(self.content_scroll)
            # Timer controls
            self.content_view.addSubview_(self.timer_label)
            self.content_view.addSubview_(self.timer_input)
            self.content_view.addSubview_(self.timer_set_button)
            self.content_view.addSubview_(self.timer_display)
            self.content_view.addSubview_(self.progress_container)
            # Teleprompter controls
            self.content_view.addSubview_(self.play_button)
            self.content_view.addSubview_(self.reset_button)
            self.content_view.addSubview_(self.speed_label)
            self.content_view.addSubview_(self.speed_slider)
            self.content_view.addSubview_(self.font_label)
            self.content_view.addSubview_(self.font_smaller)
            self.content_view.addSubview_(self.font_larger)
            self.content_view.addSubview_(self.transparency_label)
            self.content_view.addSubview_(self.transparency_slider)
            # Focus bar controls
            self.content_view.addSubview_(self.focus_toggle_label)
            self.content_view.addSubview_(self.focus_toggle_button)
            self.content_view.addSubview_(self.focus_width_label)
            self.content_view.addSubview_(self.focus_width_slider)
            # Action buttons
            self.content_view.addSubview_(self.presentation_button)
            self.content_view.addSubview_(self.mirror_button)
            self.content_view.addSubview_(self.refresh_button)
            
            logger.info("Setting window content view...")
            self.window.setContentView_(self.content_view)
            
            # Add observer for window resize
            from Foundation import NSNotificationCenter
            NSNotificationCenter.defaultCenter().addObserver_selector_name_object_(
                self,
                "windowDidResize:",
                "NSWindowDidResizeNotification",
                self.window
            )
            
            # Apply screen capture protection and colors based on main controller's state
            logger.info("Applying protection state...")
            self.update_protection_state()
            
            # Load content
            logger.info("Loading initial content...")
            self.refresh_list()
            
            logger.info("Showing window...")
            self.window.makeKeyAndOrderFront_(None)
            logger.info("✓ Browse Content window created and displayed")
            
        except Exception as e:
            logger.error("ERROR creating Browse Content window: %s" % str(e))
            import traceback
            traceback.print_exc()
    
    def refresh_list(self):
        """Refresh the content list and populate tab bar"""
        logger.info("=== REFRESHING CONTENT LIST ===")
        try:
            self.table_data = self.main_controller.content_manager.get_all_content()
            logger.info("Loaded %d items from database" % len(self.table_data))
            print("Loaded %d items from database" % len(self.table_data))
            
            self.current_page = 0
            self.update_tabs()
                
        except Exception as e:
            logger.error("Error loading content: %s" % str(e))
            print("Error loading content:", str(e))
            import traceback
            traceback.print_exc()
    
    def update_tabs(self):
        """Update the tab bar to show current page of tabs"""
        if len(self.table_data) == 0:
            self.tab_bar.setSegmentCount_(1)
            self.tab_bar.setLabel_forSegment_("No Content", 0)
            self.tab_bar.setEnabled_forSegment_(False, 0)
            self.content_text.setString_("No content found.\n\nAdd content using the '➕ Add Content...' menu.")
            self.prev_button.setEnabled_(False)
            self.next_button.setEnabled_(False)
            return
        
        # Calculate range for current page
        start_idx = self.current_page * self.tabs_per_page
        end_idx = min(start_idx + self.tabs_per_page, len(self.table_data))
        page_items = self.table_data[start_idx:end_idx]
        
        # Configure segmented control
        self.tab_bar.setSegmentCount_(len(page_items))
        
        for i, item in enumerate(page_items):
            # Truncate title to 15 characters
            title = item['title']
            display_title = title[:15] + "..." if len(title) > 15 else title
            
            self.tab_bar.setLabel_forSegment_(display_title, i)
            self.tab_bar.setWidth_forSegment_(100, i)
            
            # Set tooltip to show full title on hover
            self.tab_bar.setToolTip_forSegment_(title, i)
        
        # Select first tab and show its content
        self.tab_bar.setSelectedSegment_(0)
        self.content_text.setString_(page_items[0]['content'])
        
        # Update button states
        self.prev_button.setEnabled_(self.current_page > 0)
        total_pages = (len(self.table_data) + self.tabs_per_page - 1) // self.tabs_per_page
        self.next_button.setEnabled_(self.current_page < total_pages - 1)
        
        logger.info("Showing page %d with %d tabs" % (self.current_page + 1, len(page_items)))
    
    def calculate_tabs_per_page(self):
        """Calculate how many tabs fit based on current window width"""
        if not self.window:
            return 5
        
        # Get current window width
        window_width = self.window.frame().size.width
        
        # Available width for tabs (window width - prev button - next button - margins)
        # prev_button: 80px, next_button: 80px, margins: 20px on each side = 200px total
        available_width = window_width - 200
        
        # Each tab is approximately 100px wide
        tab_width = 100
        
        # Calculate how many tabs fit (minimum 3, maximum 10)
        tabs_that_fit = max(3, min(10, int(available_width / tab_width)))
        
        return tabs_that_fit
    
    def windowDidResize_(self, notification):
        """Handle window resize to adjust number of visible titles"""
        try:
            # Get current window width
            window_width = self.window.frame().size.width
            
            # Reposition Next button to stay at right edge with proper margin
            next_button_x = window_width - 100  # 80px button + 20px margin
            current_frame = self.next_button.frame()
            self.next_button.setFrame_(NSMakeRect(next_button_x, current_frame.origin.y, 
                                                   current_frame.size.width, current_frame.size.height))
            
            # Adjust tab bar width to fit between prev and next buttons
            tab_bar_width = window_width - 220  # 20 + 80 (prev) + 20 (gap) + 20 (gap) + 80 (next) = 220
            tab_frame = self.tab_bar.frame()
            self.tab_bar.setFrame_(NSMakeRect(110, tab_frame.origin.y, 
                                               tab_bar_width, tab_frame.size.height))
            
            new_tabs_per_page = self.calculate_tabs_per_page()
            
            if new_tabs_per_page != self.tabs_per_page:
                # Recalculate current page to maintain roughly the same content
                if len(self.table_data) > 0:
                    # Get the currently selected index in the overall list
                    current_global_index = self.current_page * self.tabs_per_page
                    
                    # Update tabs per page
                    self.tabs_per_page = new_tabs_per_page
                    
                    # Recalculate page number to show same content
                    self.current_page = current_global_index // self.tabs_per_page
                    
                    # Update the display
                    self.update_tabs()
        except Exception as e:
            logger.error("Error handling window resize: %s" % str(e))
    
    def previousPage_(self, sender):
        """Go to previous page of tabs"""
        if self.current_page > 0:
            self.current_page -= 1
            self.update_tabs()
    
    def nextPage_(self, sender):
        """Go to next page of tabs"""
        total_pages = (len(self.table_data) + self.tabs_per_page - 1) // self.tabs_per_page
        if self.current_page < total_pages - 1:
            self.current_page += 1
            self.update_tabs()
    
    def tabChanged_(self, sender):
        """Handle tab selection change"""
        selected_index = sender.selectedSegment()
        logger.info("Tab changed to index: %d" % selected_index)
        
        # Calculate actual index in table_data
        start_idx = self.current_page * self.tabs_per_page
        actual_index = start_idx + selected_index
        
        if actual_index >= 0 and actual_index < len(self.table_data):
            item = self.table_data[actual_index]
            self.content_text.setString_(item['content'])
            logger.info("Displayed: %s" % item['title'])
    
    def addContent_(self, sender):
        """Open the Add Content window"""
        logger.info("Opening Add Content window from Browse Content")
        try:
            from datetime import datetime
            
            # Create input window if it doesn't exist
            if not hasattr(self, 'input_window') or self.input_window is None:
                from AppKit import NSMiniaturizableWindowMask, NSTitledWindowMask, NSClosableWindowMask, NSFloatingWindowLevel, NSBezelStyleRounded
                
                frame = NSMakeRect(200, 400, 520, 420)
                style_mask = NSTitledWindowMask | NSClosableWindowMask | NSMiniaturizableWindowMask
                
                self.input_window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
                    frame,
                    style_mask,
                    NSBackingStoreBuffered,
                    False
                )
                
                self.input_window.setTitle_("Add New Content")
                self.input_window.setLevel_(NSFloatingWindowLevel)
                self.input_window.setReleasedWhenClosed_(False)
                
                self.input_content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 520, 420))
                
                # ID label and field - store as instance variables
                self.input_id_label = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 370, 60, 20))
                self.input_id_label.setStringValue_("ID")
                self.input_id_label.setBezeled_(False)
                self.input_id_label.setDrawsBackground_(False)
                self.input_id_label.setEditable_(False)
                
                self.id_field = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 345, 460, 22))
                self.id_field.setEditable_(False)
                self.id_field.setBezeled_(False)
                self.id_field.setDrawsBackground_(False)
                self.id_field.setTextColor_(NSColor.grayColor())
                
                # Timestamp label and field
                self.input_timestamp_label = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 315, 100, 20))
                self.input_timestamp_label.setStringValue_("Timestamp")
                self.input_timestamp_label.setBezeled_(False)
                self.input_timestamp_label.setDrawsBackground_(False)
                self.input_timestamp_label.setEditable_(False)
                
                self.timestamp_field = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 290, 460, 22))
                self.timestamp_field.setEditable_(False)
                self.timestamp_field.setBezeled_(False)
                self.timestamp_field.setDrawsBackground_(False)
                self.timestamp_field.setTextColor_(NSColor.grayColor())
                
                # Title label and field
                self.input_title_label = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 250, 60, 20))
                self.input_title_label.setStringValue_("Title")
                self.input_title_label.setBezeled_(False)
                self.input_title_label.setDrawsBackground_(False)
                self.input_title_label.setEditable_(False)
                
                self.title_input_field = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 215, 460, 28))
                self.title_input_field.setPlaceholderString_("Enter a descriptive title...")
                self.title_input_field.setFont_(NSFont.systemFontOfSize_(14))
                self.title_input_field.setEditable_(True)
                self.title_input_field.setSelectable_(True)
                
                # Content label
                self.input_content_label = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 175, 100, 20))
                self.input_content_label.setStringValue_("Content")
                self.input_content_label.setBezeled_(False)
                self.input_content_label.setDrawsBackground_(False)
                self.input_content_label.setEditable_(False)
                
                # Content input field
                self.input_scroll_view = NSScrollView.alloc().initWithFrame_(NSMakeRect(30, 70, 460, 100))
                self.content_input_field = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, 460, 100))
                self.content_input_field.setFont_(NSFont.systemFontOfSize_(14))
                self.content_input_field.setEditable_(True)
                self.content_input_field.setSelectable_(True)
                self.content_input_field.setRichText_(False)
                self.content_input_field.setAllowsUndo_(True)
                self.content_input_field.setImportsGraphics_(False)
                self.input_scroll_view.setDocumentView_(self.content_input_field)
                self.input_scroll_view.setHasVerticalScroller_(True)
                self.input_scroll_view.setBorderType_(NSTextFieldSquareBezel)
                
                # Cancel button
                self.input_cancel_button = NSButton.alloc().initWithFrame_(NSMakeRect(30, 20, 100, 32))
                self.input_cancel_button.setTitle_("Cancel")
                self.input_cancel_button.setBezelStyle_(NSBezelStyleRounded)
                self.input_cancel_button.setTarget_(self)
                self.input_cancel_button.setAction_("cancelInput:")
                
                # Save button
                self.input_save_button = NSButton.alloc().initWithFrame_(NSMakeRect(390, 20, 100, 32))
                self.input_save_button.setTitle_("Save")
                self.input_save_button.setBezelStyle_(NSBezelStyleRounded)
                self.input_save_button.setTarget_(self)
                self.input_save_button.setAction_("saveInput:")
                self.input_save_button.setKeyEquivalent_("\r")
                
                # Add all to content view
                self.input_content_view.addSubview_(self.input_id_label)
                self.input_content_view.addSubview_(self.id_field)
                self.input_content_view.addSubview_(self.input_timestamp_label)
                self.input_content_view.addSubview_(self.timestamp_field)
                self.input_content_view.addSubview_(self.input_title_label)
                self.input_content_view.addSubview_(self.title_input_field)
                self.input_content_view.addSubview_(self.input_content_label)
                self.input_content_view.addSubview_(self.input_scroll_view)
                self.input_content_view.addSubview_(self.input_cancel_button)
                self.input_content_view.addSubview_(self.input_save_button)
                
                self.input_window.setContentView_(self.input_content_view)
            
            # Update auto-generated fields
            next_id = len(self.table_data) + 1
            self.id_field.setStringValue_(str(next_id))
            self.timestamp_field.setStringValue_(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            
            # Clear input fields
            self.title_input_field.setStringValue_("")
            self.content_input_field.setString_("")
            
            self.input_window.makeKeyAndOrderFront_(None)
            self.input_window.makeFirstResponder_(self.title_input_field)
            
        except Exception as e:
            logger.error("Error opening Add Content window: %s" % str(e))
            import traceback
            traceback.print_exc()
    
    def cancelInput_(self, sender):
        """Cancel input and close window"""
        if self.input_window:
            self.input_window.close()
    
    def saveInput_(self, sender):
        """Save the new content"""
        try:
            title = self.title_input_field.stringValue()
            content = self.content_input_field.string()
            
            if not title or not content:
                logger.warning("Title and content are required")
                return
            
            # Save to database
            self.main_controller.content_manager.add_content(title, content)
            logger.info(f"Added new content: {title}")
            
            # Refresh the list
            self.refresh_list()
            
            # Close the input window
            self.input_window.close()
            
        except Exception as e:
            logger.error("Error saving content: %s" % str(e))
            import traceback
            traceback.print_exc()
    
    def refreshList_(self, sender):
        """Refresh button handler"""
        self.refresh_list()
    
    def openDatabase_(self, sender):
        """Reveal database file in Finder"""
        logger.info("Opening database file location")
        import subprocess
        db_path = self.main_controller.content_manager.get_db_path()
        logger.info("Database path: %s" % db_path)
        # Reveal in Finder
        subprocess.call(['open', '-R', db_path])
    
    def closeWindow_(self, sender):
        """Close the content list window"""
        # Stop scrolling if active
        if self.is_playing:
            self.pause()
        
        if self.window is not None:
            self.window.orderOut_(None)
            self.window = None  # Force recreation on next open
    
    def showManageContent_(self, sender):
        """Show the manage content window with a simple list view for editing/deleting entries"""
        logger.info("=== OPENING MANAGE CONTENT WINDOW ===")
        try:
            # Create window
            frame = NSMakeRect(100, 100, 900, 600)
            style_mask = NSTitledWindowMask | NSClosableWindowMask | NSResizableWindowMask | NSMiniaturizableWindowMask
            
            self.manage_window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
                frame, style_mask, NSBackingStoreBuffered, False
            )
            
            self.manage_window.setTitle_("Manage Content")
            self.manage_window.setLevel_(NSNormalWindowLevel)
            self.manage_window.setReleasedWhenClosed_(False)  # Prevent premature release
            
            # Create content view
            self.manage_content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 900, 600))
            
            # Create a text view to display the list (simpler than NSTableView)
            self.manage_scroll_view = NSScrollView.alloc().initWithFrame_(NSMakeRect(20, 100, 860, 480))
            self.manage_scroll_view.setHasVerticalScroller_(True)
            self.manage_scroll_view.setBorderType_(NSTextFieldSquareBezel)
            self.manage_scroll_view.setAutoresizingMask_(NSViewWidthSizable | NSViewHeightSizable)
            
            self.manage_list_text = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, 860, 480))
            self.manage_list_text.setFont_(NSFont.monospacedSystemFontOfSize_weight_(12, 0.0))
            self.manage_list_text.setEditable_(False)
            self.manage_list_text.setSelectable_(True)
            self.manage_scroll_view.setDocumentView_(self.manage_list_text)
            
            # ID input field for selection
            self.manage_id_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 60, 80, 24))
            self.manage_id_label.setStringValue_("Entry ID:")
            self.manage_id_label.setBezeled_(False)
            self.manage_id_label.setDrawsBackground_(False)
            self.manage_id_label.setEditable_(False)
            
            self.manage_id_input = NSTextField.alloc().initWithFrame_(NSMakeRect(100, 60, 60, 24))
            self.manage_id_input.setPlaceholderString_("ID")
            
            # Control buttons
            self.manage_edit_button = NSButton.alloc().initWithFrame_(NSMakeRect(170, 55, 100, 32))
            self.manage_edit_button.setTitle_("Edit")
            self.manage_edit_button.setBezelStyle_(NSBezelStyleRounded)
            self.manage_edit_button.setTarget_(self)
            self.manage_edit_button.setAction_("editEntryById:")
            
            self.manage_delete_button = NSButton.alloc().initWithFrame_(NSMakeRect(280, 55, 100, 32))
            self.manage_delete_button.setTitle_("Delete")
            self.manage_delete_button.setBezelStyle_(NSBezelStyleRounded)
            self.manage_delete_button.setTarget_(self)
            self.manage_delete_button.setAction_("deleteEntryById:")
            
            self.manage_refresh_button = NSButton.alloc().initWithFrame_(NSMakeRect(390, 55, 80, 32))
            self.manage_refresh_button.setTitle_("Refresh")
            self.manage_refresh_button.setBezelStyle_(NSBezelStyleRounded)
            self.manage_refresh_button.setTarget_(self)
            self.manage_refresh_button.setAction_("refreshManageList:")
            
            self.manage_close_button = NSButton.alloc().initWithFrame_(NSMakeRect(800, 55, 80, 32))
            self.manage_close_button.setTitle_("Close")
            self.manage_close_button.setBezelStyle_(NSBezelStyleRounded)
            self.manage_close_button.setTarget_(self)
            self.manage_close_button.setAction_("closeManageWindow:")
            
            # Add instruction label
            self.manage_instruction = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 15, 600, 30))
            self.manage_instruction.setStringValue_("Enter the ID number from the list above, then click Edit or Delete")
            self.manage_instruction.setBezeled_(False)
            self.manage_instruction.setDrawsBackground_(False)
            self.manage_instruction.setEditable_(False)
            self.manage_instruction.setTextColor_(NSColor.secondaryLabelColor())
            
            # Add to content view
            self.manage_content_view.addSubview_(self.manage_scroll_view)
            self.manage_content_view.addSubview_(self.manage_id_label)
            self.manage_content_view.addSubview_(self.manage_id_input)
            self.manage_content_view.addSubview_(self.manage_edit_button)
            self.manage_content_view.addSubview_(self.manage_delete_button)
            self.manage_content_view.addSubview_(self.manage_refresh_button)
            self.manage_content_view.addSubview_(self.manage_close_button)
            self.manage_content_view.addSubview_(self.manage_instruction)
            
            self.manage_window.setContentView_(self.manage_content_view)
            
            # Load and display data
            self.refreshManageList_(None)
            
            # Apply protection state
            self.update_manage_window_protection()
            
            self.manage_window.makeKeyAndOrderFront_(None)
            logger.info("✓ Manage Content window created and displayed")
            
        except Exception as e:
            logger.error("ERROR creating Manage Content window: %s" % str(e))
            import traceback
            traceback.print_exc()
    
    def update_manage_window_protection(self):
        """Update manage window protection based on main controller's protection state"""
        if self.manage_window is None:
            return
        
        from Foundation import NSUserDefaults
        defaults = NSUserDefaults.standardUserDefaults()
        
        if self.main_controller.is_protected:
            self.manage_window.setSharingType_(NSWindowSharingNone)
            window_r = defaults.floatForKey_("ProtectedWindowBG_R") or PROTECTED_WINDOW_BG[0]
            window_g = defaults.floatForKey_("ProtectedWindowBG_G") or PROTECTED_WINDOW_BG[1]
            window_b = defaults.floatForKey_("ProtectedWindowBG_B") or PROTECTED_WINDOW_BG[2]
            window_color = self._get_cached_color('p_manage_window', window_r, window_g, window_b, PROTECTED_WINDOW_BG[3])
            self.manage_window.setBackgroundColor_(window_color)
        else:
            self.manage_window.setSharingType_(NSWindowSharingReadOnly)
            window_r = defaults.floatForKey_("NormalWindowBG_R") or NORMAL_WINDOW_BG[0]
            window_g = defaults.floatForKey_("NormalWindowBG_G") or NORMAL_WINDOW_BG[1]
            window_b = defaults.floatForKey_("NormalWindowBG_B") or NORMAL_WINDOW_BG[2]
            window_color = self._get_cached_color('n_manage_window', window_r, window_g, window_b, NORMAL_WINDOW_BG[3])
            self.manage_window.setBackgroundColor_(window_color)
    
    def _cleanup_edit_window(self):
        """Clean up edit window references to prevent dangling pointers"""
        self.current_edit_window = None
        self.edit_content_view = None
        self.edit_title_label = None
        self.edit_title_field = None
        self.edit_content_label = None
        self.edit_scroll_view = None
        self.edit_content_field = None
        self.edit_cancel_btn = None
        self.edit_save_btn = None

    def closeEditWindow_(self, sender):
        """Close edit window without saving"""
        if hasattr(self, 'current_edit_window') and self.current_edit_window:
            self.current_edit_window.close()
            self._cleanup_edit_window()
    
    def saveEditedEntry_(self, sender):
        """Save edited entry"""
        if not hasattr(self, 'current_edit_id'):
            return
        
        new_title = self.edit_title_field.stringValue()
        new_content = self.edit_content_field.string()
        
        # Update in database
        self.main_controller.content_manager.update_content(self.current_edit_id, new_title, new_content)
        
        # Refresh list
        self.refreshManageList_(None)
        
        # Close edit window
        if hasattr(self, 'current_edit_window') and self.current_edit_window:
            self.current_edit_window.close()
            self._cleanup_edit_window()
        
        logger.info("Saved changes for ID %d" % self.current_edit_id)
    
    def refreshManageList_(self, sender):
        """Refresh the manage content list"""
        self.manage_table_data = self.main_controller.content_manager.get_all_content()
        
        # Build text display
        if not self.manage_table_data:
            display_text = "No content entries found.\n\nUse 'Add Content' to create new entries."
        else:
            lines = ["ID    | Timestamp           | Title                          | Content Preview"]
            lines.append("-" * 100)
            for item in self.manage_table_data:
                content_preview = (item.get('content', '') or '')[:50].replace('\n', ' ')
                if len(item.get('content', '') or '') > 50:
                    content_preview += "..."
                title = (item.get('title', '') or '')[:30]
                timestamp = (item.get('timestamp', '') or '')[:19]
                lines.append(f"{item['id']:<5} | {timestamp:<19} | {title:<30} | {content_preview}")
            display_text = "\n".join(lines)
        
        if hasattr(self, 'manage_list_text') and self.manage_list_text:
            self.manage_list_text.setString_(display_text)
        logger.info("Manage list refreshed with %d items" % len(self.manage_table_data))
    
    def editEntryById_(self, sender):
        """Edit entry by ID from input field"""
        try:
            entry_id = int(self.manage_id_input.stringValue())
        except ValueError:
            self._showAlert_message_("Invalid ID", "Please enter a valid numeric ID")
            return
        
        # Find the item
        item = None
        for i in self.manage_table_data:
            if i['id'] == entry_id:
                item = i
                break
        
        if not item:
            self._showAlert_message_("Not Found", f"No entry found with ID {entry_id}")
            return
        
        # Open edit window (reusing existing method logic)
        self._openEditWindow_(item)
    
    def deleteEntryById_(self, sender):
        """Delete entry by ID from input field"""
        try:
            entry_id = int(self.manage_id_input.stringValue())
        except ValueError:
            self._showAlert_message_("Invalid ID", "Please enter a valid numeric ID")
            return
        
        # Find the item
        item = None
        for i in self.manage_table_data:
            if i['id'] == entry_id:
                item = i
                break
        
        if not item:
            self._showAlert_message_("Not Found", f"No entry found with ID {entry_id}")
            return
        
        # Confirm deletion
        from AppKit import NSAlert, NSAlertFirstButtonReturn
        alert = NSAlert.alloc().init()
        alert.setMessageText_("Delete Content?")
        alert.setInformativeText_(f"Are you sure you want to delete '{item['title']}'? This cannot be undone.")
        alert.addButtonWithTitle_("Delete")
        alert.addButtonWithTitle_("Cancel")
        
        response = alert.runModal()
        
        if response == NSAlertFirstButtonReturn:
            self.main_controller.content_manager.delete_content(entry_id)
            logger.info("Deleted content ID %d" % entry_id)
            self.refreshManageList_(None)
    
    def _showAlert_message_(self, title, message):
        """Show a simple alert"""
        from AppKit import NSAlert
        alert = NSAlert.alloc().init()
        alert.setMessageText_(title)
        alert.setInformativeText_(message)
        alert.addButtonWithTitle_("OK")
        alert.runModal()
    
    def _openEditWindow_(self, item):
        """Open edit window for an item"""
        self.current_edit_window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(200, 200, 600, 500),
            NSTitledWindowMask | NSClosableWindowMask,
            NSBackingStoreBuffered,
            False
        )
        self.current_edit_window.setTitle_("Edit Content - ID %d" % item['id'])
        self.current_edit_window.setReleasedWhenClosed_(False)
        
        self.edit_content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 600, 500))
        
        # Title field
        self.edit_title_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 450, 60, 20))
        self.edit_title_label.setStringValue_("Title:")
        self.edit_title_label.setBezeled_(False)
        self.edit_title_label.setDrawsBackground_(False)
        self.edit_title_label.setEditable_(False)
        
        self.edit_title_field = NSTextField.alloc().initWithFrame_(NSMakeRect(80, 448, 500, 24))
        self.edit_title_field.setStringValue_(item['title'] or "")
        
        # Content field
        self.edit_content_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 410, 80, 20))
        self.edit_content_label.setStringValue_("Content:")
        self.edit_content_label.setBezeled_(False)
        self.edit_content_label.setDrawsBackground_(False)
        self.edit_content_label.setEditable_(False)
        
        self.edit_scroll_view = NSScrollView.alloc().initWithFrame_(NSMakeRect(20, 60, 560, 340))
        self.edit_scroll_view.setHasVerticalScroller_(True)
        self.edit_scroll_view.setBorderType_(NSTextFieldSquareBezel)
        
        self.edit_content_field = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, 560, 340))
        self.edit_content_field.setString_(item['content'] or "")
        self.edit_content_field.setFont_(NSFont.systemFontOfSize_(14))
        self.edit_scroll_view.setDocumentView_(self.edit_content_field)
        
        # Buttons
        self.edit_cancel_btn = NSButton.alloc().initWithFrame_(NSMakeRect(380, 15, 100, 32))
        self.edit_cancel_btn.setTitle_("Cancel")
        self.edit_cancel_btn.setBezelStyle_(NSBezelStyleRounded)
        self.edit_cancel_btn.setTarget_(self)
        self.edit_cancel_btn.setAction_("closeEditWindow:")
        
        self.edit_save_btn = NSButton.alloc().initWithFrame_(NSMakeRect(490, 15, 90, 32))
        self.edit_save_btn.setTitle_("Save")
        self.edit_save_btn.setBezelStyle_(NSBezelStyleRounded)
        self.edit_save_btn.setTarget_(self)
        self.edit_save_btn.setAction_("saveEditedEntry:")
        
        # Add all to view
        self.edit_content_view.addSubview_(self.edit_title_label)
        self.edit_content_view.addSubview_(self.edit_title_field)
        self.edit_content_view.addSubview_(self.edit_content_label)
        self.edit_content_view.addSubview_(self.edit_scroll_view)
        self.edit_content_view.addSubview_(self.edit_cancel_btn)
        self.edit_content_view.addSubview_(self.edit_save_btn)
        
        self.current_edit_window.setContentView_(self.edit_content_view)
        self.current_edit_id = item['id']
        
        self.current_edit_window.makeKeyAndOrderFront_(None)
    
    def closeManageWindow_(self, sender):
        """Close the manage content window"""
        if self.manage_window is not None:
            self.manage_window.close()
            self.manage_window = None
    
    def togglePresentationMode_(self, sender):
        """Toggle presentation mode with larger fonts and cleaner UI"""
        self.is_presentation_mode = not self.is_presentation_mode
        
        if self.is_presentation_mode:
            # Enable presentation mode
            self.presentation_button.setTitle_("■")
            
            # Save current font size
            self.normal_font_size = self.current_font_size
            
            # Set large presentation font
            self.current_font_size = self.presentation_font_size
            self.content_text.setFont_(NSFont.systemFontOfSize_(self.presentation_font_size))
            
            # Hide control buttons for cleaner view
            self.play_button.setHidden_(True)
            self.speed_slider.setHidden_(True)
            self.transparency_slider.setHidden_(True)
            self.focus_toggle_button.setHidden_(True)
            self.focus_width_slider.setHidden_(True)
            
            # Maximize window for better presentation
            from AppKit import NSScreen
            screen = NSScreen.mainScreen()
            screen_frame = screen.visibleFrame()
            # Use most of the screen but leave menu bar visible
            presentation_frame = NSMakeRect(
                screen_frame.origin.x + 50,
                screen_frame.origin.y + 50,
                screen_frame.size.width - 100,
                screen_frame.size.height - 100
            )
            self.window.setFrame_display_animate_(presentation_frame, True, True)
            
            # Increase content scroll area
            content_frame = self.content_scroll.frame()
            content_frame.origin.y = 60  # Just above bottom controls
            content_frame.size.height = screen_frame.size.height - 220
            self.content_scroll.setFrame_(content_frame)
            
            logger.info("Presentation mode: ON (Font: %d)" % self.presentation_font_size)
        else:
            # Disable presentation mode
            self.presentation_button.setTitle_("□")
            
            # Restore normal font size
            self.current_font_size = self.normal_font_size
            self.content_text.setFont_(NSFont.systemFontOfSize_(self.current_font_size))
            
            # Show controls again
            self.play_button.setHidden_(False)
            self.speed_slider.setHidden_(False)
            self.transparency_slider.setHidden_(False)
            self.focus_toggle_button.setHidden_(False)
            self.focus_width_slider.setHidden_(False)
            
            # Restore original window size
            original_frame = NSMakeRect(100, 100, 750, 550)
            self.window.setFrame_display_animate_(original_frame, True, True)
            
            # Restore content scroll area
            content_frame = self.content_scroll.frame()
            content_frame.origin.y = 90
            content_frame.size.height = 410
            self.content_scroll.setFrame_(content_frame)
            
            logger.info("Presentation mode: OFF (Font: %d)" % self.current_font_size)
    
    def toggleMirrorMode_(self, sender):
        """Toggle mirror mode for external camera setups"""
        try:
            self.is_mirror_mode = not self.is_mirror_mode
            
            if self.is_mirror_mode:
                # Enable mirror mode
                self.mirror_button.setTitle_("◁▷")
                
                # Apply horizontal flip using NSAffineTransform
                transform = NSAffineTransform.alloc().init()
                # Scale by -1 on X axis to flip horizontally
                transform.scaleXBy_yBy_(-1.0, 1.0)
                
                # Get the text view's bounds
                bounds = self.content_text.bounds()
                # Translate to keep text in the same position after flip
                transform.translateXBy_yBy_(-bounds.size.width, 0.0)
                
                # Apply transform to the text view
                self.content_text.setBoundsRotation_(0)
                self.content_text.setFrameRotation_(0)
                
                # Use affine transform on the view
                if not self.content_text.wantsLayer():
                    self.content_text.setWantsLayer_(True)
                
                # Convert NSAffineTransform to CGAffineTransform for layer
                layer = self.content_text.layer()
                if layer:
                    # Create simple scale transform for the layer
                    # Setting affinity transform directly
                    layer.setAffineTransform_(transform.transformStruct())
                
                logger.info("Mirror mode: ON (Text flipped horizontally for camera)")
                
            else:
                # Disable mirror mode
                self.mirror_button.setTitle_("⟷")
                
                # Reset transform to identity
                layer = self.content_text.layer()
                if layer:
                    identity_transform = NSAffineTransform.alloc().init()
                    layer.setAffineTransform_(identity_transform.transformStruct())
                
                logger.info("Mirror mode: OFF (Text normal orientation)")
                
        except Exception as e:
            logger.error("Error toggling mirror mode: %s" % str(e))
            import traceback
            traceback.print_exc()
    
    def _get_cached_color(self, key, r, g, b, a):
        """Get or create a cached NSColor object"""
        color_key = f"{key}_{r}_{g}_{b}_{a}"
        if color_key not in self.cached_colors:
            self.cached_colors[color_key] = NSColor.colorWithCalibratedRed_green_blue_alpha_(r, g, b, a)
        return self.cached_colors[color_key]
    
    def update_protection_state(self):
        """Update window protection and colors based on main controller's protection state"""
        if self.window is None:
            return
        
        from Foundation import NSUserDefaults
        defaults = NSUserDefaults.standardUserDefaults()
        
        if self.main_controller.is_protected:
            # Protected: invisible during screen sharing, green tint
            self.window.setSharingType_(NSWindowSharingNone)
            
            # Get protected colors from settings or use defaults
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
            
            window_color = self._get_cached_color('p_window', window_r, window_g, window_b, PROTECTED_WINDOW_BG[3])
            text_color = self._get_cached_color('p_text', text_r, text_g, text_b, PROTECTED_TEXT_BG[3])
            
            self.window.setBackgroundColor_(window_color)
            # Use setBackgroundColor instead of CGColor to avoid memory issues
            self.content_view.setBackgroundColor_(window_color)
            self.content_text.setBackgroundColor_(text_color)
            logger.info("✓ Browse Content protected (invisible, green tint)")
        else:
            # Unprotected: visible during screen sharing, gray
            self.window.setSharingType_(NSWindowSharingReadOnly)
            
            # Get normal colors from settings or use defaults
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
            
            window_color = self._get_cached_color('n_window', window_r, window_g, window_b, NORMAL_WINDOW_BG[3])
            text_color = self._get_cached_color('n_text', text_r, text_g, text_b, NORMAL_TEXT_BG[3])
            
            self.window.setBackgroundColor_(window_color)
            # Use setBackgroundColor instead of CGColor to avoid memory issues
            self.content_view.setBackgroundColor_(window_color)
            self.content_text.setBackgroundColor_(text_color)
            logger.info("✓ Browse Content unprotected (visible, gray)")
    
    def togglePlay_(self, sender):
        """Toggle play/pause for teleprompter mode"""
        if self.is_playing:
            self.pause()
        else:
            self.play()
    
    def play(self):
        """Start auto-scrolling"""
        self.is_playing = True
        self.play_button.setTitle_("⏸ Pause")
        
        # Start timer if duration is set
        if self.timer_duration > 0 and self.timer_start_time is None:
            import time
            self.timer_start_time = time.time()
            self.timer_elapsed = 0
        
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
        # Update timer if active
        if self.timer_duration > 0 and self.timer_start_time is not None:
            import time
            self.timer_elapsed = time.time() - self.timer_start_time
            remaining = max(0, self.timer_duration - self.timer_elapsed)
            
            # Update timer display
            minutes = int(remaining // 60)
            seconds = int(remaining % 60)
            self.timer_display.setStringValue_("%02d:%02d" % (minutes, seconds))
            
            # Update progress bar
            if self.timer_duration > 0:
                progress = self.timer_elapsed / self.timer_duration
                progress = min(1.0, progress)  # Cap at 100%
                
                # Get container width dynamically
                container_width = self.progress_container.frame().size.width
                fill_width = container_width * progress
                
                # Update fill width
                fill_frame = self.progress_fill.frame()
                fill_frame.size.width = fill_width
                self.progress_fill.setFrame_(fill_frame)
                
                # Change color to red when 80% complete (last 20%)
                if progress >= 0.8:
                    from Quartz import CGColorCreateGenericRGB
                    self.progress_fill.layer().setBackgroundColor_(CGColorCreateGenericRGB(0.9, 0.2, 0.2, 1.0))
                    self.timer_display.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.9, 0.2, 0.2, 1.0))
                else:
                    from Quartz import CGColorCreateGenericRGB
                    self.progress_fill.layer().setBackgroundColor_(CGColorCreateGenericRGB(0.2, 0.8, 0.2, 1.0))
                    self.timer_display.setTextColor_(NSColor.blackColor())
            
            # Log when timer completes but don't stop playback
            if remaining <= 0:
                logger.info("Timer completed - continuing playback")
        
        # Get current scroll position
        clip_view = self.content_scroll.contentView()
        bounds = clip_view.bounds()
        
        # Calculate new position
        new_y = bounds.origin.y + self.scroll_speed
        
        # Get document height
        doc_view = self.content_scroll.documentView()
        doc_height = doc_view.frame().size.height
        visible_height = self.content_scroll.frame().size.height
        
        # Check if we've reached the end
        if new_y + visible_height >= doc_height:
            # Auto-pause at end
            self.pause()
            return
        
        # Scroll to new position
        new_point = bounds.origin
        new_point.y = new_y
        clip_view.scrollToPoint_(new_point)
        self.content_scroll.reflectScrolledClipView_(clip_view)
        
        # Update focus bar position if enabled
        if self.focus_bar_enabled:
            self.update_focus_bar_position()
    
    def setTimer_(self, sender):
        """Set timer duration from input field"""
        try:
            minutes_str = self.timer_input.stringValue()
            if minutes_str:
                minutes = int(minutes_str)
                if minutes > 0:
                    self.timer_duration = minutes * 60  # Convert to seconds
                    self.timer_elapsed = 0
                    self.timer_start_time = None
                    
                    # Update display
                    self.timer_display.setStringValue_("%02d:%02d" % (minutes, 0))
                    
                    # Reset progress bar
                    fill_frame = self.progress_fill.frame()
                    fill_frame.size.width = 0
                    self.progress_fill.setFrame_(fill_frame)
                    from Quartz import CGColorCreateGenericRGB
                    self.progress_fill.layer().setBackgroundColor_(CGColorCreateGenericRGB(0.2, 0.8, 0.2, 1.0))
                    self.timer_display.setTextColor_(NSColor.blackColor())
                    
                    logger.info("Timer set to %d minutes" % minutes)
                else:
                    logger.warning("Timer must be greater than 0")
            else:
                # Clear timer
                self.timer_duration = 0
                self.timer_elapsed = 0
                self.timer_start_time = None
                self.timer_display.setStringValue_("--:--")
                fill_frame = self.progress_fill.frame()
                fill_frame.size.width = 0
                self.progress_fill.setFrame_(fill_frame)
                logger.info("Timer cleared")
        except ValueError:
            logger.warning("Invalid timer input - must be a number")
    
    def resetPosition_(self, sender):
        """Reset scroll to top"""
        clip_view = self.content_scroll.contentView()
        bounds = clip_view.bounds()
        bounds.origin.y = 0
        clip_view.scrollToPoint_(bounds.origin)
        self.content_scroll.reflectScrolledClipView_(clip_view)
        
        # Pause if playing
        if self.is_playing:
            self.pause()
        
        # Reset timer
        if self.timer_duration > 0:
            self.timer_elapsed = 0
            self.timer_start_time = None
            minutes = int(self.timer_duration // 60)
            self.timer_display.setStringValue_("%02d:00" % minutes)
            
            # Reset progress bar
            fill_frame = self.progress_fill.frame()
            fill_frame.size.width = 0
            self.progress_fill.setFrame_(fill_frame)
            from Quartz import CGColorCreateGenericRGB
            self.progress_fill.layer().setBackgroundColor_(CGColorCreateGenericRGB(0.2, 0.8, 0.2, 1.0))
            self.timer_display.setTextColor_(NSColor.blackColor())
        
        logger.info("Scroll position reset to top")
    
    def speedChanged_(self, sender):
        """Update scroll speed from slider"""
        self.scroll_speed = sender.doubleValue()
        logger.info("Speed changed to: %.2f" % self.scroll_speed)
    
    def increaseFontSize_(self, sender):
        """Increase text font size"""
        self.current_font_size = min(self.current_font_size + 4, 72)  # Max 72pt
        self.content_text.setFont_(NSFont.systemFontOfSize_(self.current_font_size))
        logger.info("Font size increased to: %d" % self.current_font_size)
    
    def decreaseFontSize_(self, sender):
        """Decrease text font size"""
        self.current_font_size = max(self.current_font_size - 4, 12)  # Min 12pt
        self.content_text.setFont_(NSFont.systemFontOfSize_(self.current_font_size))
        logger.info("Font size decreased to: %d" % self.current_font_size)
    
    def transparencyChanged_(self, sender):
        """Update window transparency from slider"""
        self.window_alpha = sender.doubleValue()
        self.window.setAlphaValue_(self.window_alpha)
        logger.info("Window transparency changed to: %.2f" % self.window_alpha)
    
    def toggleFocusBar_(self, sender):
        """Toggle focus bar highlight mode"""
        self.focus_bar_enabled = not self.focus_bar_enabled
        
        if self.focus_bar_enabled:
            self.focus_toggle_button.setTitle_("ON")
            self.update_focus_bar_position()
            self.top_overlay.setHidden_(False)
            self.bottom_overlay.setHidden_(False)
            logger.info("Focus bar enabled")
        else:
            self.focus_toggle_button.setTitle_("OFF")
            self.top_overlay.setHidden_(True)
            self.bottom_overlay.setHidden_(True)
            logger.info("Focus bar disabled")
    
    def focusWidthChanged_(self, sender):
        """Update focus bar width from slider"""
        self.focus_bar_height = int(sender.doubleValue())
        if self.focus_bar_enabled:
            self.update_focus_bar_position()
        logger.info("Focus bar height changed to: %d" % self.focus_bar_height)
    
    def update_focus_bar_position(self):
        """Update the position and size of focus bar overlays"""
        if not self.top_overlay or not self.bottom_overlay:
            return
        
        scroll_frame = self.content_scroll.frame()
        scroll_height = scroll_frame.size.height
        scroll_width = scroll_frame.size.width
        
        # Calculate center focus area
        center_y = scroll_height / 2.0
        focus_top = center_y - (self.focus_bar_height / 2.0)
        focus_bottom = center_y + (self.focus_bar_height / 2.0)
        
        # Update top overlay (from top of scroll view to top of focus area)
        top_height = max(0, focus_top)
        self.top_overlay.setFrame_(NSMakeRect(0, focus_bottom, scroll_width, top_height))
        
        # Update bottom overlay (from bottom of focus area to bottom of scroll view)
        bottom_height = max(0, scroll_height - focus_bottom)
        self.bottom_overlay.setFrame_(NSMakeRect(0, 0, scroll_width, focus_bottom - self.focus_bar_height))
