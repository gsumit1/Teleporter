"""
Window Controller for Teleporter
Manages the floating notes window and its interactions
"""

import logging
from AppKit import (
    NSApplication, NSApp, NSWindow, NSTextView, NSScrollView, NSView, NSTextField,
    NSMakeRect, NSMakeSize, NSColor, NSFont, NSMenuItem, NSMenu,
    NSFloatingWindowLevel, NSBorderlessWindowMask, NSBackingStoreBuffered,
    NSStatusBar, NSVariableStatusItemLength, NSWindowSharingNone,
    NSWindowSharingReadOnly, NSLeftTextAlignment, NSRightTextAlignment, NSEvent,
    NSEventMaskKeyDown, NSBezierPath, NSMouseEntered, NSMouseExited,
    NSTrackingArea, NSTrackingMouseEnteredAndExited, NSTrackingActiveAlways,
    NSCursor, NSButton, NSBezelStyleRounded, NSCenterTextAlignment,
    NSTitledWindowMask, NSClosableWindowMask, NSMiniaturizableWindowMask,
    NSUtilityWindowMask, NSTextFieldSquareBezel, NSResizableWindowMask
)
from Foundation import NSObject, NSUserDefaults, NSMakePoint
import objc

from .constants import *

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)



class ResizeHandleView(NSView):
    """Custom view for handling window resize via mouse drag"""
    
    def initWithFrame_controller_(self, frame, controller):
        self = objc.super(ResizeHandleView, self).initWithFrame_(frame)
        if self is None:
            return None
        self.controller = controller
        self.is_dragging = False
        self.drag_start_point = None
        self.initial_window_frame = None
        return self
    
    def drawRect_(self, rect):
        """Draw resize handle indicator"""
        # Draw three diagonal lines in the corner
        NSColor.colorWithCalibratedWhite_alpha_(0.5, 0.3).set()
        path = NSBezierPath.bezierPath()
        path.setLineWidth_(1.0)
        
        # Three lines
        for i in range(3):
            offset = (i + 1) * 3
            path.moveToPoint_(NSMakePoint(self.bounds().size.width - offset, 0))
            path.lineToPoint_(NSMakePoint(self.bounds().size.width, offset))
        
        path.stroke()
    
    def mouseEntered_(self, event):
        """Change cursor when hovering over resize handle"""
        cursor = NSCursor.alloc().initWithImage_hotSpot_(
            NSCursor.closedHandCursor().image(),
            NSMakePoint(8, 8)
        )
        cursor.push()
    
    def mouseExited_(self, event):
        """Restore cursor when leaving resize handle"""
        NSCursor.pop()
    
    def mouseDown_(self, event):
        """Start resize drag"""
        self.is_dragging = True
        self.drag_start_point = NSEvent.mouseLocation()
        self.initial_window_frame = self.controller.window.frame()
    
    def mouseDragged_(self, event):
        """Handle resize drag"""
        if not self.is_dragging:
            return
        
        current_point = NSEvent.mouseLocation()
        delta_x = current_point.x - self.drag_start_point.x
        delta_y = current_point.y - self.drag_start_point.y
        
        # Calculate new size
        new_width = max(WINDOW_MIN_WIDTH, min(WINDOW_MAX_WIDTH, 
                       self.initial_window_frame.size.width + delta_x))
        new_height = max(WINDOW_MIN_HEIGHT, min(WINDOW_MAX_HEIGHT, 
                        self.initial_window_frame.size.height - delta_y))
        
        # Update window size
        self.controller._resize_window(int(new_width), int(new_height))
    
    def mouseUp_(self, event):
        """End resize drag"""
        self.is_dragging = False
        self.drag_start_point = None
        self.initial_window_frame = None
    
    def updateTrackingAreas(self):
        """Set up tracking area for cursor changes"""
        for area in self.trackingAreas():
            self.removeTrackingArea_(area)
        
        tracking_area = NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
            self.bounds(),
            NSTrackingMouseEnteredAndExited | NSTrackingActiveAlways,
            self,
            None
        )
        self.addTrackingArea_(tracking_area)


class InputWindowController(NSObject):
    """Controller for the input window to add content"""
    
    def initWithMainController_(self, main_controller):
        self = objc.super(InputWindowController, self).init()
        if self is None:
            return None
        
        self.main_controller = main_controller
        self.window = None
        self.title_field = None
        self.input_field = None
        return self
    
    def showInputWindow_(self, sender):
        """Show the input window"""
        logger.info("Opening Add Content window")
        if self.window is not None:
            # Clear previous content and focus
            self.title_field.setStringValue_("")
            self.input_field.setString_("")
            self.window.makeKeyAndOrderFront_(None)
            self.window.makeFirstResponder_(self.title_field)
            logger.info("Reusing existing Add Content window")
            return
        
        # Create window
        frame = NSMakeRect(200, 400, 450, 250)
        style_mask = NSTitledWindowMask | NSClosableWindowMask | NSMiniaturizableWindowMask | NSUtilityWindowMask
        
        self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            frame,
            style_mask,
            NSBackingStoreBuffered,
            False
        )
        
        self.window.setTitle_("Add Content to Teleporter")
        self.window.setLevel_(NSFloatingWindowLevel)
        
        # Create content view
        content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 450, 250))
        
        # Title label
        title_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 210, 100, 20))
        title_label.setStringValue_("Title:")
        title_label.setBezeled_(False)
        title_label.setDrawsBackground_(False)
        title_label.setEditable_(False)
        title_label.setSelectable_(False)
        title_label.setFont_(NSFont.boldSystemFontOfSize_(12))
        
        # Title input field
        self.title_field = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 185, 410, 24))
        self.title_field.setPlaceholderString_("Enter a title for this content")
        
        # Content label
        content_label = NSTextField.alloc().initWithFrame_(NSMakeRect(20, 155, 100, 20))
        content_label.setStringValue_("Content:")
        content_label.setBezeled_(False)
        content_label.setDrawsBackground_(False)
        content_label.setEditable_(False)
        content_label.setSelectable_(False)
        content_label.setFont_(NSFont.boldSystemFontOfSize_(12))
        
        # Input text field (multiline)
        scroll_view = NSScrollView.alloc().initWithFrame_(NSMakeRect(20, 60, 410, 90))
        self.input_field = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, 410, 90))
        self.input_field.setFont_(NSFont.systemFontOfSize_(13))
        self.input_field.setEditable_(True)
        self.input_field.setSelectable_(True)
        self.input_field.setRichText_(False)
        self.input_field.setImportsGraphics_(False)
        self.input_field.setUsesFontPanel_(False)
        self.input_field.setAllowsUndo_(True)
        self.input_field.setFieldEditor_(True)
        self.input_field.setContinuousSpellCheckingEnabled_(False)
        self.input_field.setAutomaticQuoteSubstitutionEnabled_(False)
        self.input_field.setAutomaticLinkDetectionEnabled_(False)
        self.input_field.textContainer().setWidthTracksTextView_(True)
        self.input_field.setMinSize_(NSMakeSize(0, 90))
        self.input_field.setMaxSize_(NSMakeSize(410, 10000))
        scroll_view.setDocumentView_(self.input_field)
        scroll_view.setHasVerticalScroller_(True)
        scroll_view.setBorderType_(NSTextFieldSquareBezel)
        
        # Save button
        save_button = NSButton.alloc().initWithFrame_(NSMakeRect(250, 15, 80, 30))
        save_button.setTitle_("Save")
        save_button.setBezelStyle_(NSBezelStyleRounded)
        save_button.setTarget_(self)
        save_button.setAction_("saveContent:")
        
        # Cancel button
        cancel_button = NSButton.alloc().initWithFrame_(NSMakeRect(350, 15, 80, 30))
        cancel_button.setTitle_("Cancel")
        cancel_button.setBezelStyle_(NSBezelStyleRounded)
        cancel_button.setTarget_(self)
        cancel_button.setAction_("closeWindow:")
        
        # Add all to content view
        content_view.addSubview_(title_label)
        content_view.addSubview_(self.title_field)
        content_view.addSubview_(content_label)
        content_view.addSubview_(scroll_view)
        content_view.addSubview_(save_button)
        content_view.addSubview_(cancel_button)
        
        self.window.setContentView_(content_view)
        self.window.makeKeyAndOrderFront_(None)
        
        # Make the title field first responder
        self.window.makeFirstResponder_(self.title_field)
    
    def saveContent_(self, sender):
        """Save the content to Excel file"""
        logger.info("=== SAVE CONTENT TRIGGERED ===")
        try:
            title = self.title_field.stringValue()
            content = self.input_field.string()
            
            logger.info("Title: '%s'" % title)
            logger.info("Content length: %d chars" % len(content))
            
            if not title or len(title.strip()) == 0:
                logger.warning("Title is empty - aborting save")
                print("Title is required!")
                return
            
            if not content or len(content.strip()) == 0:
                logger.warning("Content is empty - aborting save")
                print("Content is required!")
                return
            
            # Save to Excel
            logger.info("Calling content_manager.add_content()")
            content_id = self.main_controller.content_manager.add_content(title, content)
            logger.info("✓ Content saved successfully with ID: %s" % content_id)
            print("Content saved with ID: %s" % content_id)
            
            # Refresh the content list window if open
            if hasattr(self.main_controller, 'content_list_controller') and self.main_controller.content_list_controller.window is not None:
                logger.info("Refreshing content list window")
                self.main_controller.content_list_controller.refresh_list()
            
        except Exception as e:
            logger.error("Error saving content: %s" % str(e))
            print("Error saving content:", str(e))
            import traceback
            traceback.print_exc()
        finally:
            # Clear fields
            logger.info("Clearing input fields and closing window")
            self.title_field.setStringValue_("")
            self.input_field.setString_("")
            self.closeWindow_(sender)
    
    def closeWindow_(self, sender):
        """Close the input window"""
        if self.window is not None:
            self.window.orderOut_(None)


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


class NotesWindowController(NSObject):
    """Controller for the floating notes window"""
    
    def init(self):
        self = objc.super(NotesWindowController, self).init()
        if self is None:
            return None
        
        self.is_visible = False
        self.is_protected = True  # Screen capture protection enabled by default
        
        # Current window size
        self.current_width = WINDOW_WIDTH
        self.current_height = WINDOW_HEIGHT
        
        # Load saved notes
        defaults = NSUserDefaults.standardUserDefaults()
        self.saved_notes = defaults.stringForKey_(NOTES_STORAGE_KEY) or ""
        
        # Import and create content manager
        from .content_manager import ContentManager
        self.content_manager = ContentManager()
        
        # Create input window controller
        self.input_controller = InputWindowController.alloc().initWithMainController_(self)
        
        # Create content list controller
        self.content_list_controller = ContentListController.alloc().initWithMainController_(self)
        
        # Create window
        self.create_window()
        
        # Create menu bar item
        self.create_menubar()
        
        # Set up global hotkey observer
        self.setup_hotkeys()
        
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
        
        show_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Show Notes (⌃N)", "showWindow:", ""
        )
        show_item.setTarget_(self)
        
        hide_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Hide Notes (Esc)", "hideWindow:", ""
        )
        hide_item.setTarget_(self)
        
        # Toggle protection menu item
        self.protection_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "🔒 Protection: ON", "toggleProtection:", ""
        )
        self.protection_item.setTarget_(self)
        
        # Window size controls
        increase_size_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Increase Size (⌘+)", "increaseSize:", "+"
        )
        increase_size_item.setTarget_(self)
        
        decrease_size_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Decrease Size (⌘-)", "decreaseSize:", "-"
        )
        decrease_size_item.setTarget_(self)
        
        reset_size_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Reset Size", "resetSize:", ""
        )
        reset_size_item.setTarget_(self)
        
        # Add content menu item
        add_content_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "➕ Add Content...", "showInputWindow:", ""
        )
        add_content_item.setTarget_(self.input_controller)
        
        # Browse content menu item
        browse_content_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "📋 Browse Content...", "showContentList:", ""
        )
        browse_content_item.setTarget_(self.content_list_controller)
        
        quit_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Quit Teleporter", "terminate:", ""
        )
        
        menu.addItem_(show_item)
        menu.addItem_(hide_item)
        menu.addItem_(NSMenuItem.separatorItem())
        menu.addItem_(add_content_item)
        menu.addItem_(browse_content_item)
        menu.addItem_(NSMenuItem.separatorItem())
        menu.addItem_(self.protection_item)
        menu.addItem_(NSMenuItem.separatorItem())
        menu.addItem_(increase_size_item)
        menu.addItem_(decrease_size_item)
        menu.addItem_(reset_size_item)
        menu.addItem_(NSMenuItem.separatorItem())
        menu.addItem_(quit_item)
        
        self.status_item.setMenu_(menu)
    
    def setup_hotkeys(self):
        """Set up keyboard event monitoring"""
        NSEvent.addLocalMonitorForEventsMatchingMask_handler_(
            NSEventMaskKeyDown,
            self.handle_key_event
        )
    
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
        if self.is_visible:
            self.hideWindow_(None)
        else:
            self.showWindow_(None)
    
    def toggleProtection_(self, sender):
        """Toggle screen capture protection on/off"""
        self.is_protected = not self.is_protected
        
        if self.is_protected:
            self.window.setSharingType_(NSWindowSharingNone)
            self.protection_item.setTitle_("🔒 Protection: ON")
        else:
            self.window.setSharingType_(NSWindowSharingReadOnly)
            self.protection_item.setTitle_("🔓 Protection: OFF")
        
        self.update_status_icon()
        self.update_window_border()
    
    def increaseSize_(self, sender):
        """Increase window size"""
        new_width = min(self.current_width + SIZE_INCREMENT, WINDOW_MAX_WIDTH)
        new_height = min(self.current_height + SIZE_INCREMENT, WINDOW_MAX_HEIGHT)
        
        # Show window if hidden
        if not self.is_visible:
            self.showWindow_(None)
        
        self._resize_window(new_width, new_height)
    
    def decreaseSize_(self, sender):
        """Decrease window size"""
        new_width = max(self.current_width - SIZE_INCREMENT, WINDOW_MIN_WIDTH)
        new_height = max(self.current_height - SIZE_INCREMENT, WINDOW_MIN_HEIGHT)
        
        # Show window if hidden
        if not self.is_visible:
            self.showWindow_(None)
        
        self._resize_window(new_width, new_height)
    
    def resetSize_(self, sender):
        """Reset window to default size"""
        # Show window if hidden
        if not self.is_visible:
            self.showWindow_(None)
        
        self._resize_window(WINDOW_WIDTH, WINDOW_HEIGHT)
    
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
        if self.is_protected:
            self.status_item.setTitle_(ICON_PROTECTED)
        else:
            self.status_item.setTitle_(ICON_NORMAL)
    
    def update_window_border(self):
        """Update window colors based on protection status"""
        if self.is_protected:
            # Green-tinted when protected
            self.header_view.layer().setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*PROTECTED_HEADER_COLOR).CGColor()
            )
            self.window.setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*PROTECTED_WINDOW_BG)
            )
            self.text_view.setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*PROTECTED_TEXT_BG)
            )
        else:
            # Gray when not protected
            self.header_view.layer().setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*NORMAL_HEADER_COLOR).CGColor()
            )
            self.window.setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*NORMAL_WINDOW_BG)
            )
            self.text_view.setBackgroundColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(*NORMAL_TEXT_BG)
            )
    
    def textDidChange_(self, notification):
        """Auto-save notes when text changes"""
        text = self.text_view.string()
        defaults = NSUserDefaults.standardUserDefaults()
        defaults.setObject_forKey_(text, NOTES_STORAGE_KEY)
        defaults.synchronize()
    
    def terminate_(self, sender):
        """Quit the application"""
        NSApp.terminate_(sender)
