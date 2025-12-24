"""
Content List Controller
Manages the window for browsing and selecting saved content
"""

import logging
from AppKit import (
    NSWindow, NSView, NSTextField, NSTextView, NSScrollView, NSButton,
    NSMakeRect, NSFont, NSTitledWindowMask, NSClosableWindowMask,
    NSResizableWindowMask, NSMiniaturizableWindowMask, NSBackingStoreBuffered,
    NSFloatingWindowLevel, NSTextFieldSquareBezel, NSBezelStyleRounded
)
from Foundation import NSObject
import objc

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
        return self
    
    def showContentList_(self, sender):
        """Show the content list window"""
        logger.info("=== OPENING BROWSE CONTENT WINDOW ===")
        try:
            if self.window is not None:
                logger.info("Reusing existing Browse window - refreshing list")
                self.refresh_list()
                self.window.makeKeyAndOrderFront_(None)
                return
            
            logger.info("Creating new Browse Content window...")
            # Create window
            frame = NSMakeRect(100, 100, 700, 500)
            style_mask = NSTitledWindowMask | NSClosableWindowMask | NSResizableWindowMask | NSMiniaturizableWindowMask
            
            logger.info("Allocating window...")
            self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
                frame,
                style_mask,
                NSBackingStoreBuffered,
                False
            )
            
            logger.info("Setting window properties...")
            self.window.setTitle_("Saved Content - Select to Display")
            self.window.setLevel_(NSFloatingWindowLevel)
            
            # Create content view
            logger.info("Creating content view...")
            content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 700, 500))
            
            # Create scroll view for content list
            logger.info("Creating scroll view...")
            scroll_view = NSScrollView.alloc().initWithFrame_(NSMakeRect(20, 80, 660, 390))
            scroll_view.setHasVerticalScroller_(True)
            scroll_view.setBorderType_(NSTextFieldSquareBezel)
            
            # Create text view to display content list
            logger.info("Creating text view...")
            self.list_view = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, 660, 390))
            self.list_view.setFont_(NSFont.fontWithName_size_("Menlo", 11))
            self.list_view.setEditable_(False)
            self.list_view.setSelectable_(True)
            scroll_view.setDocumentView_(self.list_view)
            
            logger.info("Creating input fields and buttons...")
            # ID input field
            id_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 45, 150, 20))
            id_label.setStringValue_("Enter ID or Title:")
            id_label.setBezeled_(False)
            id_label.setDrawsBackground_(False)
            id_label.setEditable_(False)
            id_label.setSelectable_(False)
            
            self.id_field = NSTextField.alloc().initWithFrame_(NSMakeRect(170, 43, 200, 24))
            self.id_field.setPlaceholderString_("ID or title")
            
            # Display button
            display_button = NSButton.alloc().initWithFrame_(NSMakeRect(380, 40, 100, 30))
            display_button.setTitle_("Display")
            display_button.setBezelStyle_(NSBezelStyleRounded)
            display_button.setTarget_(self)
            display_button.setAction_("displayContent:")
            
            # Refresh button
            refresh_button = NSButton.alloc().initWithFrame_(NSMakeRect(490, 40, 90, 30))
            refresh_button.setTitle_("Refresh")
            refresh_button.setBezelStyle_(NSBezelStyleRounded)
            refresh_button.setTarget_(self)
            refresh_button.setAction_("refreshList:")
            
            # Open Excel button
            excel_button = NSButton.alloc().initWithFrame_(NSMakeRect(590, 40, 90, 30))
            excel_button.setTitle_("Open Excel")
            excel_button.setBezelStyle_(NSBezelStyleRounded)
            excel_button.setTarget_(self)
            excel_button.setAction_("openExcel:")
            
            # Close button
            close_button = NSButton.alloc().initWithFrame_(NSMakeRect(590, 10, 90, 25))
            close_button.setTitle_("Close")
            close_button.setBezelStyle_(NSBezelStyleRounded)
            close_button.setTarget_(self)
            close_button.setAction_("closeWindow:")
            
            logger.info("Adding all subviews to content view...")
            # Add all to content view
            content_view.addSubview_(scroll_view)
            content_view.addSubview_(id_label)
            content_view.addSubview_(self.id_field)
            content_view.addSubview_(display_button)
            content_view.addSubview_(refresh_button)
            content_view.addSubview_(excel_button)
            content_view.addSubview_(close_button)
            
            logger.info("Setting window content view...")
            self.window.setContentView_(content_view)
            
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
        """Refresh the content list from Excel"""
        logger.info("=== REFRESHING CONTENT LIST ===")
        try:
            self.table_data = self.main_controller.content_manager.get_all_content()
            logger.info("Loaded %d items from Excel" % len(self.table_data))
            print("Loaded %d items from Excel" % len(self.table_data))
            
            # Format for display
            display_text = "=" * 80 + "\n"
            display_text += "  ID  |  Timestamp           |  Title                    |  Preview\n"
            display_text += "=" * 80 + "\n"
            
            if len(self.table_data) == 0:
                display_text += "\n   No content found. Add content using '➕ Add Content...' menu.\n\n"
            else:
                for item in self.table_data:
                    content_preview = item['content'][:25] + "..." if len(item['content']) > 25 else item['content']
                    content_preview = content_preview.replace('\n', ' ')
                    title_truncated = item['title'][:20] if len(item['title']) > 20 else item['title']
                    timestamp_str = str(item['timestamp']) if item['timestamp'] else ""
                    display_text += "  %-4s |  %-19s |  %-25s |  %s\n" % (item['id'], timestamp_str[:19], title_truncated, content_preview)
            
            display_text += "=" * 80 + "\n"
            display_text += "\nTotal: %d items\n\n" % len(self.table_data)
            display_text += "Excel file: %s\n\n" % self.main_controller.content_manager.get_excel_path()
            display_text += "Instructions:\n"
            display_text += "• Enter an ID number or partial title in the field below\n"
            display_text += "• Click 'Display' to show the content in your Teleporter window\n"
            display_text += "• Click 'Open Excel' to edit the file directly\n"
            
            self.list_view.setString_(display_text)
        except Exception as e:
            error_text = "Error loading content:\n%s" % str(e)
            print(error_text)
            import traceback
            traceback.print_exc()
            self.list_view.setString_(error_text)
    
    def refreshList_(self, sender):
        """Refresh button handler"""
        self.refresh_list()
    
    def displayContent_(self, sender):
        """Display selected content in main teleporter window"""
        logger.info("=== DISPLAY CONTENT TRIGGERED ===")
        try:
            search_term = self.id_field.stringValue()
            logger.info("Search term: '%s'" % search_term)
            
            if not search_term or len(search_term.strip()) == 0:
                logger.warning("Search term is empty")
                print("Please enter an ID or title")
                return
            
            # Try to parse as ID first
            content_item = None
            try:
                content_id = int(search_term)
                logger.info("Searching by ID: %d" % content_id)
                content_item = self.main_controller.content_manager.get_content_by_id(content_id)
            except ValueError:
                # Search by title
                logger.info("Searching by title: '%s'" % search_term)
                matches = self.main_controller.content_manager.get_content_by_title(search_term)
                if matches:
                    content_item = matches[0]  # Take first match
                    logger.info("Found %d matches, using first one" % len(matches))
            
            if content_item:
                logger.info("Displaying content: '%s'" % content_item['title'])
                # Display in main teleporter window
                self.main_controller.text_view.setString_(content_item['content'])
                
                # Show main window
                if not self.main_controller.is_visible:
                    logger.info("Showing main window")
                    self.main_controller.showWindow_(None)
                
                print("Displaying: %s" % content_item['title'])
            else:
                logger.warning("No content found for: %s" % search_term)
                print("No content found for: %s" % search_term)
        
        except Exception as e:
            logger.error("Error displaying content: %s" % str(e))
            print("Error displaying content:", str(e))
            import traceback
            traceback.print_exc()
    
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
