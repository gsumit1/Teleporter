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
from Foundation import NSObject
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
        # Cache color objects to prevent memory issues
        self.cached_colors = {}
        self.table_data = []
        self.current_page = 0
        self.tabs_per_page = 5
        self.is_playing = False
        self.scroll_speed = 1.0
        self.timer = None
        self.current_font_size = 15
        self.window_alpha = 1.0  # Default fully opaque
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
            self.prev_button.setTitle_("Previous")
            self.prev_button.setBezelStyle_(NSBezelStyleRounded)
            self.prev_button.setTarget_(self)
            self.prev_button.setAction_("previousPage:")
            self.prev_button.setAutoresizingMask_(NSViewMinYMargin)
            
            # Next button
            self.next_button = NSButton.alloc().initWithFrame_(NSMakeRect(650, 510, 80, 30))
            self.next_button.setTitle_("Next")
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
            self.top_overlay.layer().setBackgroundColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.0, 0.0, 0.0, self.focus_bar_opacity).CGColor())
            self.top_overlay.setHidden_(True)
            self.content_scroll.addSubview_(self.top_overlay)
            
            # Bottom overlay (dims text below focus area)
            self.bottom_overlay = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, scroll_frame.size.width, 0))
            self.bottom_overlay.setWantsLayer_(True)
            self.bottom_overlay.layer().setBackgroundColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.0, 0.0, 0.0, self.focus_bar_opacity).CGColor())
            self.bottom_overlay.setHidden_(True)
            self.content_scroll.addSubview_(self.bottom_overlay)
            
            logger.info("Creating timer controls...")
            # Timer controls row at bottom
            timer_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 60, 50, 20))
            timer_label.setStringValue_("Timer:")
            timer_label.setBezeled_(False)
            timer_label.setDrawsBackground_(False)
            timer_label.setEditable_(False)
            timer_label.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            self.timer_input = NSTextField.alloc().initWithFrame_(NSMakeRect(70, 58, 40, 22))
            self.timer_input.setPlaceholderString_("min")
            self.timer_input.setAlignment_(1)  # Center align
            self.timer_input.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            timer_set_button = NSButton.alloc().initWithFrame_(NSMakeRect(115, 56, 45, 28))
            timer_set_button.setTitle_("Set")
            timer_set_button.setBezelStyle_(NSBezelStyleRounded)
            timer_set_button.setTarget_(self)
            timer_set_button.setAction_("setTimer:")
            timer_set_button.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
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
            self.progress_container = NSView.alloc().initWithFrame_(NSMakeRect(250, 60, 350, 20))
            self.progress_container.setAutoresizingMask_(NSViewWidthSizable | NSViewMaxYMargin)
            
            # Progress bar background
            self.progress_bg = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 350, 20))
            self.progress_bg.setWantsLayer_(True)
            self.progress_bg.layer().setBackgroundColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.2, 0.2, 0.2, 1.0).CGColor())
            self.progress_bg.layer().setCornerRadius_(4.0)
            self.progress_container.addSubview_(self.progress_bg)
            
            # Progress bar fill
            self.progress_fill = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 0, 20))
            self.progress_fill.setWantsLayer_(True)
            self.progress_fill.layer().setBackgroundColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.2, 0.8, 0.2, 1.0).CGColor())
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
            reset_button = NSButton.alloc().initWithFrame_(NSMakeRect(85, 15, 60, 32))
            reset_button.setTitle_("⏹")
            reset_button.setBezelStyle_(NSBezelStyleRounded)
            reset_button.setTarget_(self)
            reset_button.setAction_("resetPosition:")
            reset_button.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            # Speed label
            speed_label = NSTextField.alloc().initWithFrame_(NSMakeRect(155, 25, 40, 20))
            speed_label.setStringValue_("Spd:")
            speed_label.setBezeled_(False)
            speed_label.setDrawsBackground_(False)
            speed_label.setEditable_(False)
            speed_label.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            # Speed slider
            self.speed_slider = NSSlider.alloc().initWithFrame_(NSMakeRect(195, 20, 80, 25))
            self.speed_slider.setMinValue_(0.1)
            self.speed_slider.setMaxValue_(5.0)
            self.speed_slider.setDoubleValue_(1.0)
            self.speed_slider.setTarget_(self)
            self.speed_slider.setAction_("speedChanged:")
            self.speed_slider.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            # Font size controls
            font_label = NSTextField.alloc().initWithFrame_(NSMakeRect(285, 25, 35, 20))
            font_label.setStringValue_("Font:")
            font_label.setBezeled_(False)
            font_label.setDrawsBackground_(False)
            font_label.setEditable_(False)
            font_label.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxYMargin)
            
            font_smaller = NSButton.alloc().initWithFrame_(NSMakeRect(320, 15, 35, 32))
            font_smaller.setTitle_("A-")
            font_smaller.setBezelStyle_(NSBezelStyleRounded)
            font_smaller.setTarget_(self)
            font_smaller.setAction_("decreaseFontSize:")
            font_smaller.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxYMargin)
            
            font_larger = NSButton.alloc().initWithFrame_(NSMakeRect(360, 15, 35, 32))
            font_larger.setTitle_("A+")
            font_larger.setBezelStyle_(NSBezelStyleRounded)
            font_larger.setTarget_(self)
            font_larger.setAction_("increaseFontSize:")
            font_larger.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxYMargin)
            
            # Transparency controls
            transparency_label = NSTextField.alloc().initWithFrame_(NSMakeRect(405, 25, 50, 20))
            transparency_label.setStringValue_("Alpha:")
            transparency_label.setBezeled_(False)
            transparency_label.setDrawsBackground_(False)
            transparency_label.setEditable_(False)
            transparency_label.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxYMargin)
            
            self.transparency_slider = NSSlider.alloc().initWithFrame_(NSMakeRect(455, 20, 70, 25))
            self.transparency_slider.setMinValue_(0.3)  # Min 30% opacity
            self.transparency_slider.setMaxValue_(1.0)  # Max 100% opacity
            self.transparency_slider.setDoubleValue_(1.0)
            self.transparency_slider.setTarget_(self)
            self.transparency_slider.setAction_("transparencyChanged:")
            self.transparency_slider.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxYMargin)
            
            # Focus Bar controls (aligned with timer progress at y=60)
            focus_toggle_label = NSTextField.alloc().initWithFrame_(NSMakeRect(610, 65, 45, 20))
            focus_toggle_label.setStringValue_("Focus:")
            focus_toggle_label.setBezeled_(False)
            focus_toggle_label.setDrawsBackground_(False)
            focus_toggle_label.setEditable_(False)
            focus_toggle_label.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxYMargin)
            
            self.focus_toggle_button = NSButton.alloc().initWithFrame_(NSMakeRect(655, 60, 50, 24))
            self.focus_toggle_button.setTitle_("OFF")
            self.focus_toggle_button.setBezelStyle_(NSBezelStyleRounded)
            self.focus_toggle_button.setTarget_(self)
            self.focus_toggle_button.setAction_("toggleFocusBar:")
            self.focus_toggle_button.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxYMargin)
            
            # Focus bar width slider
            focus_width_label = NSTextField.alloc().initWithFrame_(NSMakeRect(16, 95, 35, 20))
            focus_width_label.setStringValue_("Size:")
            focus_width_label.setBezeled_(False)
            focus_width_label.setDrawsBackground_(False)
            focus_width_label.setEditable_(False)
            focus_width_label.setAutoresizingMask_(NSViewMaxXMargin | NSViewMaxYMargin)
            
            self.focus_width_slider = NSSlider.alloc().initWithFrame_(NSMakeRect(51, 92, 224, 20))
            self.focus_width_slider.setMinValue_(50)  # Min 50px focus height
            self.focus_width_slider.setMaxValue_(300)  # Max 300px focus height
            self.focus_width_slider.setDoubleValue_(100)
            self.focus_width_slider.setTarget_(self)
            self.focus_width_slider.setAction_("focusWidthChanged:")
            self.focus_width_slider.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxYMargin)
            
            logger.info("Creating buttons...")
            # Add Content button
            add_button = NSButton.alloc().initWithFrame_(NSMakeRect(535, 15, 70, 32))
            add_button.setTitle_("+ Add")
            add_button.setBezelStyle_(NSBezelStyleRounded)
            add_button.setTarget_(self)
            add_button.setAction_("addContent:")
            add_button.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxYMargin)
            
            # Refresh button
            refresh_button = NSButton.alloc().initWithFrame_(NSMakeRect(610, 15, 60, 32))
            refresh_button.setTitle_("↻")
            refresh_button.setBezelStyle_(NSBezelStyleRounded)
            refresh_button.setTarget_(self)
            refresh_button.setAction_("refreshList:")
            refresh_button.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxYMargin)
            
            # Open Excel button
            excel_button = NSButton.alloc().initWithFrame_(NSMakeRect(675, 15, 55, 32))
            excel_button.setTitle_("Excel")
            excel_button.setBezelStyle_(NSBezelStyleRounded)
            excel_button.setTarget_(self)
            excel_button.setAction_("openExcel:")
            excel_button.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxYMargin)
            
            logger.info("Adding all subviews to content view...")
            # Add all to content view
            self.content_view.addSubview_(self.prev_button)
            self.content_view.addSubview_(self.tab_bar)
            self.content_view.addSubview_(self.next_button)
            self.content_view.addSubview_(self.content_scroll)
            # Timer controls
            self.content_view.addSubview_(timer_label)
            self.content_view.addSubview_(self.timer_input)
            self.content_view.addSubview_(timer_set_button)
            self.content_view.addSubview_(self.timer_display)
            self.content_view.addSubview_(self.progress_container)
            # Teleprompter controls
            self.content_view.addSubview_(self.play_button)
            self.content_view.addSubview_(reset_button)
            self.content_view.addSubview_(speed_label)
            self.content_view.addSubview_(self.speed_slider)
            self.content_view.addSubview_(font_label)
            self.content_view.addSubview_(font_smaller)
            self.content_view.addSubview_(font_larger)
            self.content_view.addSubview_(transparency_label)
            self.content_view.addSubview_(self.transparency_slider)
            # Focus bar controls
            self.content_view.addSubview_(focus_toggle_label)
            self.content_view.addSubview_(self.focus_toggle_button)
            self.content_view.addSubview_(focus_width_label)
            self.content_view.addSubview_(self.focus_width_slider)
            # Action buttons
            self.content_view.addSubview_(add_button)
            self.content_view.addSubview_(refresh_button)
            self.content_view.addSubview_(excel_button)
            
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
            logger.info("Loaded %d items from Excel" % len(self.table_data))
            print("Loaded %d items from Excel" % len(self.table_data))
            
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
                
                content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 520, 420))
                
                # ID label and field
                id_label = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 370, 60, 20))
                id_label.setStringValue_("ID")
                id_label.setBezeled_(False)
                id_label.setDrawsBackground_(False)
                id_label.setEditable_(False)
                
                self.id_field = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 345, 460, 22))
                self.id_field.setEditable_(False)
                self.id_field.setBezeled_(False)
                self.id_field.setDrawsBackground_(False)
                self.id_field.setTextColor_(NSColor.grayColor())
                
                # Timestamp label and field
                timestamp_label = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 315, 100, 20))
                timestamp_label.setStringValue_("Timestamp")
                timestamp_label.setBezeled_(False)
                timestamp_label.setDrawsBackground_(False)
                timestamp_label.setEditable_(False)
                
                self.timestamp_field = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 290, 460, 22))
                self.timestamp_field.setEditable_(False)
                self.timestamp_field.setBezeled_(False)
                self.timestamp_field.setDrawsBackground_(False)
                self.timestamp_field.setTextColor_(NSColor.grayColor())
                
                # Title label and field
                title_label = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 250, 60, 20))
                title_label.setStringValue_("Title")
                title_label.setBezeled_(False)
                title_label.setDrawsBackground_(False)
                title_label.setEditable_(False)
                
                self.title_input_field = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 215, 460, 28))
                self.title_input_field.setPlaceholderString_("Enter a descriptive title...")
                self.title_input_field.setFont_(NSFont.systemFontOfSize_(14))
                
                # Content label
                content_label = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 175, 100, 20))
                content_label.setStringValue_("Content")
                content_label.setBezeled_(False)
                content_label.setDrawsBackground_(False)
                content_label.setEditable_(False)
                
                # Content input field
                scroll_view = NSScrollView.alloc().initWithFrame_(NSMakeRect(30, 70, 460, 100))
                self.content_input_field = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, 460, 100))
                self.content_input_field.setFont_(NSFont.systemFontOfSize_(14))
                scroll_view.setDocumentView_(self.content_input_field)
                scroll_view.setHasVerticalScroller_(True)
                scroll_view.setBorderType_(NSTextFieldSquareBezel)
                
                # Cancel button
                cancel_button = NSButton.alloc().initWithFrame_(NSMakeRect(30, 20, 100, 32))
                cancel_button.setTitle_("Cancel")
                cancel_button.setBezelStyle_(NSBezelStyleRounded)
                cancel_button.setTarget_(self)
                cancel_button.setAction_("cancelInput:")
                
                # Save button
                save_button = NSButton.alloc().initWithFrame_(NSMakeRect(390, 20, 100, 32))
                save_button.setTitle_("Save")
                save_button.setBezelStyle_(NSBezelStyleRounded)
                save_button.setTarget_(self)
                save_button.setAction_("saveInput:")
                save_button.setKeyEquivalent_("\\r")
                
                # Add all to content view
                content_view.addSubview_(id_label)
                content_view.addSubview_(self.id_field)
                content_view.addSubview_(timestamp_label)
                content_view.addSubview_(self.timestamp_field)
                content_view.addSubview_(title_label)
                content_view.addSubview_(self.title_input_field)
                content_view.addSubview_(content_label)
                content_view.addSubview_(scroll_view)
                content_view.addSubview_(cancel_button)
                content_view.addSubview_(save_button)
                
                self.input_window.setContentView_(content_view)
            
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
            
            # Save to Excel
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
    
    def openExcel_(self, sender):
        """Open the Excel file in default application"""
        logger.info("Opening Excel file")
        import subprocess
        excel_path = self.main_controller.content_manager.get_excel_path()
        logger.info("Excel path: %s" % excel_path)
        subprocess.call(['open', excel_path])
    
    def closeWindow_(self, sender):
        """Close the content list window"""
        # Stop scrolling if active
        if self.is_playing:
            self.pause()
        
        if self.window is not None:
            self.window.orderOut_(None)
            self.window = None  # Force recreation on next open
    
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
                    self.progress_fill.layer().setBackgroundColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.9, 0.2, 0.2, 1.0).CGColor())
                    self.timer_display.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.9, 0.2, 0.2, 1.0))
                else:
                    self.progress_fill.layer().setBackgroundColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.2, 0.8, 0.2, 1.0).CGColor())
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
                    self.progress_fill.layer().setBackgroundColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.2, 0.8, 0.2, 1.0).CGColor())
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
            self.progress_fill.layer().setBackgroundColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.2, 0.8, 0.2, 1.0).CGColor())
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
