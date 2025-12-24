"""
Input Window Controller
Manages the input window for adding new content
"""

import logging
from datetime import datetime
from AppKit import (
    NSWindow, NSView, NSTextField, NSTextView, NSScrollView, NSButton,
    NSMakeRect, NSMakeSize, NSFont, NSTitledWindowMask, NSClosableWindowMask,
    NSMiniaturizableWindowMask, NSUtilityWindowMask, NSBackingStoreBuffered,
    NSFloatingWindowLevel, NSTextFieldSquareBezel, NSBezelStyleRounded, NSColor
)
from Foundation import NSObject
import objc

logger = logging.getLogger(__name__)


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
        try:
            if self.window is not None:
                # Clear previous content and focus
                self.title_field.setStringValue_("")
                self.input_field.setString_("")
                # Update auto-generated fields
                self._update_auto_fields()
                self.window.makeKeyAndOrderFront_(None)
                self.window.makeFirstResponder_(self.title_field)
                logger.info("Reusing existing Add Content window")
                return
            
            logger.info("Creating new Add Content window...")
            # Create window - larger and more spacious
            frame = NSMakeRect(200, 400, 520, 420)
            style_mask = NSTitledWindowMask | NSClosableWindowMask | NSMiniaturizableWindowMask
            
            self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
                frame,
                style_mask,
                NSBackingStoreBuffered,
                False
            )
            
            self.window.setTitle_("Add New Content")
            self.window.setLevel_(NSFloatingWindowLevel)
            
            # Create content view with background color
            content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 520, 420))
            
            # ID label and field (read-only, auto-generated)
            id_label = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 370, 60, 20))
            id_label.setStringValue_("ID")
            id_label.setBezeled_(False)
            id_label.setDrawsBackground_(False)
            id_label.setEditable_(False)
            id_label.setSelectable_(False)
            id_label.setFont_(NSFont.systemFontOfSize_weight_(13, 0.5))
            
            self.id_field = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 345, 460, 22))
            self.id_field.setEditable_(False)
            self.id_field.setSelectable_(False)
            self.id_field.setBezeled_(False)
            self.id_field.setDrawsBackground_(False)
            self.id_field.setFont_(NSFont.systemFontOfSize_(13))
            self.id_field.setTextColor_(NSColor.grayColor())
            
            # Timestamp label and field (read-only, auto-generated)
            timestamp_label = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 315, 100, 20))
            timestamp_label.setStringValue_("Timestamp")
            timestamp_label.setBezeled_(False)
            timestamp_label.setDrawsBackground_(False)
            timestamp_label.setEditable_(False)
            timestamp_label.setSelectable_(False)
            timestamp_label.setFont_(NSFont.systemFontOfSize_weight_(13, 0.5))
            
            self.timestamp_field = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 290, 460, 22))
            self.timestamp_field.setEditable_(False)
            self.timestamp_field.setSelectable_(False)
            self.timestamp_field.setBezeled_(False)
            self.timestamp_field.setDrawsBackground_(False)
            self.timestamp_field.setFont_(NSFont.systemFontOfSize_(13))
            self.timestamp_field.setTextColor_(NSColor.grayColor())
            
            # Title label - improved styling
            title_label = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 250, 60, 20))
            title_label.setStringValue_("Title")
            title_label.setBezeled_(False)
            title_label.setDrawsBackground_(False)
            title_label.setEditable_(False)
            title_label.setSelectable_(False)
            title_label.setFont_(NSFont.systemFontOfSize_weight_(13, 0.5))  # Medium weight
            
            # Title input field - larger and more prominent
            self.title_field = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 215, 460, 28))
            self.title_field.setPlaceholderString_("Enter a descriptive title...")
            self.title_field.setFont_(NSFont.systemFontOfSize_(14))
            
            # Content label - improved styling
            content_label = NSTextField.alloc().initWithFrame_(NSMakeRect(30, 175, 100, 20))
            content_label.setStringValue_("Content")
            content_label.setBezeled_(False)
            content_label.setDrawsBackground_(False)
            content_label.setEditable_(False)
            content_label.setSelectable_(False)
            content_label.setFont_(NSFont.systemFontOfSize_weight_(13, 0.5))  # Medium weight
            
            # Input text field (multiline) - larger area
            scroll_view = NSScrollView.alloc().initWithFrame_(NSMakeRect(30, 70, 460, 100))
            self.input_field = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, 460, 100))
            self.input_field.setFont_(NSFont.systemFontOfSize_(14))
            self.input_field.setEditable_(True)
            self.input_field.setSelectable_(True)
            self.input_field.setRichText_(False)
            self.input_field.setImportsGraphics_(False)
            self.input_field.setUsesFontPanel_(False)
            self.input_field.setAllowsUndo_(True)
            self.input_field.setFieldEditor_(True)
            self.input_field.setContinuousSpellCheckingEnabled_(True)  # Enable spell check
            self.input_field.setAutomaticQuoteSubstitutionEnabled_(False)
            self.input_field.setAutomaticLinkDetectionEnabled_(False)
            self.input_field.textContainer().setWidthTracksTextView_(True)
            self.input_field.setMinSize_(NSMakeSize(0, 100))
            self.input_field.setMaxSize_(NSMakeSize(460, 10000))
            scroll_view.setDocumentView_(self.input_field)
            scroll_view.setHasVerticalScroller_(True)
            scroll_view.setBorderType_(NSTextFieldSquareBezel)
            
            # Button styling - modern appearance
            # Cancel button (left side)
            cancel_button = NSButton.alloc().initWithFrame_(NSMakeRect(30, 20, 100, 32))
            cancel_button.setTitle_("Cancel")
            cancel_button.setBezelStyle_(NSBezelStyleRounded)
            cancel_button.setTarget_(self)
            cancel_button.setAction_("closeWindow:")
            cancel_button.setKeyEquivalent_("\x1b")  # Escape key
            
            # Save button (right side, blue accent)
            save_button = NSButton.alloc().initWithFrame_(NSMakeRect(390, 20, 100, 32))
            save_button.setTitle_("Save")
            save_button.setBezelStyle_(NSBezelStyleRounded)
            save_button.setTarget_(self)
            save_button.setAction_("saveContent:")
            save_button.setKeyEquivalent_("\r")  # Return key
            
            # Add all to content view
            content_view.addSubview_(id_label)
            content_view.addSubview_(self.id_field)
            content_view.addSubview_(timestamp_label)
            content_view.addSubview_(self.timestamp_field)
            content_view.addSubview_(title_label)
            content_view.addSubview_(self.title_field)
            content_view.addSubview_(content_label)
            content_view.addSubview_(scroll_view)
            content_view.addSubview_(save_button)
            content_view.addSubview_(cancel_button)
            
            self.window.setContentView_(content_view)
            
            # Set auto-generated fields
            logger.info("Updating auto-generated fields...")
            self._update_auto_fields()
            
            logger.info("Showing window...")
            self.window.makeKeyAndOrderFront_(None)
            
            # Make the title field first responder
            self.window.makeFirstResponder_(self.title_field)
            logger.info("✓ Add Content window displayed")
            
        except Exception as e:
            logger.error("Error showing input window: %s" % str(e))
            import traceback
            traceback.print_exc()
    
    def _update_auto_fields(self):
        """Update the auto-generated ID and timestamp fields"""
        try:
            # Get next ID from content manager
            from openpyxl import load_workbook
            excel_path = self.main_controller.content_manager.get_excel_path()
            wb = load_workbook(excel_path)
            ws = wb.active
            next_id = ws.max_row  # This will be the ID
            
            # Generate current timestamp
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Update fields
            self.id_field.setStringValue_("Auto-generated: %d" % next_id)
            self.timestamp_field.setStringValue_("Auto-generated: %s" % timestamp)
            
        except Exception as e:
            logger.error("Error updating auto fields: %s" % str(e))
            self.id_field.setStringValue_("Auto-generated")
            self.timestamp_field.setStringValue_("Auto-generated")
    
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
            self.window = None  # Force recreation on next open
