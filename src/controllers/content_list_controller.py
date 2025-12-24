"""
Content List Controller
Manages the window for browsing and selecting saved content
"""

import logging
from AppKit import (
    NSWindow, NSView, NSTextField, NSTextView, NSScrollView, NSButton,
    NSMakeRect, NSFont, NSTitledWindowMask, NSClosableWindowMask,
    NSResizableWindowMask, NSMiniaturizableWindowMask, NSBackingStoreBuffered,
    NSFloatingWindowLevel, NSNormalWindowLevel, NSTextFieldSquareBezel, NSBezelStyleRounded,
    NSColor, NSSegmentedControl, NSSegmentStyleTexturedRounded,
    NSWindowSharingNone, NSWindowSharingReadOnly,
    NSViewWidthSizable, NSViewHeightSizable, NSViewMinYMargin, NSViewMaxXMargin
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
        self.table_data = []
        self.current_page = 0
        self.tabs_per_page = 5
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
            self.content_scroll = NSScrollView.alloc().initWithFrame_(NSMakeRect(20, 60, 710, 440))
            self.content_scroll.setHasVerticalScroller_(True)
            self.content_scroll.setBorderType_(NSTextFieldSquareBezel)
            self.content_scroll.setAutoresizingMask_(NSViewWidthSizable | NSViewHeightSizable)
            
            self.content_text = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, 710, 440))
            self.content_text.setFont_(NSFont.systemFontOfSize_(15))
            self.content_text.setEditable_(False)
            self.content_text.setSelectable_(True)
            self.content_scroll.setDocumentView_(self.content_text)
            
            logger.info("Creating buttons...")
            # Add Content button
            add_button = NSButton.alloc().initWithFrame_(NSMakeRect(20, 15, 120, 32))
            add_button.setTitle_("Add Content")
            add_button.setBezelStyle_(NSBezelStyleRounded)
            add_button.setTarget_(self)
            add_button.setAction_("addContent:")
            
            # Refresh button
            refresh_button = NSButton.alloc().initWithFrame_(NSMakeRect(540, 15, 90, 32))
            refresh_button.setTitle_("Refresh")
            refresh_button.setBezelStyle_(NSBezelStyleRounded)
            refresh_button.setTarget_(self)
            refresh_button.setAction_("refreshList:")
            
            # Open Excel button
            excel_button = NSButton.alloc().initWithFrame_(NSMakeRect(640, 15, 90, 32))
            excel_button.setTitle_("Open Excel")
            excel_button.setBezelStyle_(NSBezelStyleRounded)
            excel_button.setTarget_(self)
            excel_button.setAction_("openExcel:")
            
            logger.info("Adding all subviews to content view...")
            # Add all to content view
            self.content_view.addSubview_(self.prev_button)
            self.content_view.addSubview_(self.tab_bar)
            self.content_view.addSubview_(self.next_button)
            self.content_view.addSubview_(self.content_scroll)
            self.content_view.addSubview_(add_button)
            self.content_view.addSubview_(refresh_button)
            self.content_view.addSubview_(excel_button)
            
            logger.info("Setting window content view...")
            self.window.setContentView_(self.content_view)
            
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
        if hasattr(self.main_controller, 'input_controller'):
            self.main_controller.input_controller.showInputWindow_(sender)
    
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
        if self.window is not None:
            self.window.orderOut_(None)
            self.window = None  # Force recreation on next open
    
    def update_protection_state(self):
        """Update window protection and colors based on main controller's protection state"""
        if self.window is None:
            return
        
        if self.main_controller.is_protected:
            # Protected: invisible during screen sharing, green tint
            self.window.setSharingType_(NSWindowSharingNone)
            self.window.setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*PROTECTED_WINDOW_BG)
            )
            self.content_view.setWantsLayer_(True)
            self.content_view.layer().setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*PROTECTED_WINDOW_BG).CGColor()
            )
            self.content_text.setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*PROTECTED_TEXT_BG)
            )
            logger.info("✓ Browse Content protected (invisible, green tint)")
        else:
            # Unprotected: visible during screen sharing, gray
            self.window.setSharingType_(NSWindowSharingReadOnly)
            self.window.setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*NORMAL_WINDOW_BG)
            )
            self.content_view.setWantsLayer_(True)
            self.content_view.layer().setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*NORMAL_WINDOW_BG).CGColor()
            )
            self.content_text.setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*NORMAL_TEXT_BG)
            )
            logger.info("✓ Browse Content unprotected (visible, gray)")
