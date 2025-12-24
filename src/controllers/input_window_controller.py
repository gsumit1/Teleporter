"""
Input Window Controller
Manages the input window for adding new content
"""

import logging
from AppKit import (
    NSWindow, NSView, NSTextField, NSTextView, NSScrollView, NSButton,
    NSMakeRect, NSMakeSize, NSFont, NSTitledWindowMask, NSClosableWindowMask,
    NSMiniaturizableWindowMask, NSUtilityWindowMask, NSBackingStoreBuffered,
    NSFloatingWindowLevel, NSTextFieldSquareBezel, NSBezelStyleRounded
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
