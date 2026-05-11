"""
Interview Assistant Controller
Manages the interview assistant UI and workflow
Single unified window with Questions (left) and Answers (right)
"""

import logging
import time
from AppKit import (
    NSWindow, NSView, NSTextField, NSTextView, NSScrollView, NSButton,
    NSMakeRect, NSFont, NSTitledWindowMask, NSClosableWindowMask,
    NSResizableWindowMask, NSMiniaturizableWindowMask, NSBackingStoreBuffered,
    NSFloatingWindowLevel, NSNormalWindowLevel, NSStatusWindowLevel,
    NSTextFieldSquareBezel, NSBezelStyleRounded,
    NSColor, NSWindowSharingNone, NSWindowSharingReadOnly,
    NSViewWidthSizable, NSViewHeightSizable, NSViewMinYMargin, NSViewMaxYMargin,
    NSViewMinXMargin, NSViewMaxXMargin, NSBorderlessWindowMask,
    NSProgressIndicator, NSProgressIndicatorSpinningStyle,
    NSSlider
)
from Foundation import NSObject, NSUserDefaults, NSTimer, NSMakeSize, NSNotificationCenter
import objc

from ..services.llm_service import LLMService
from ..services.audio_capture_service import AudioCaptureService, MockAudioCaptureService

logger = logging.getLogger(__name__)

# Default Interview Assistant colors - Protected Mode (green tint, hidden from screen share)
IA_PROT_DEFAULT_COLORS = {
    "IAProtWindowBG": (0.08, 0.12, 0.08),
    "IAProtPanelBG": (0.05, 0.08, 0.05),
    "IAProtTextColor": (0.8, 0.9, 0.8),
    "IAProtHeaderColor": (0.7, 0.9, 0.7),
}

# Default Interview Assistant colors - Normal Mode (gray, visible to screen share)
IA_NORM_DEFAULT_COLORS = {
    "IANormWindowBG": (0.15, 0.15, 0.16),
    "IANormPanelBG": (0.12, 0.12, 0.13),
    "IANormTextColor": (0.85, 0.85, 0.88),
    "IANormHeaderColor": (0.85, 0.85, 0.88),
}


class InterviewAssistantController(NSObject):
    """Controller for the Interview Assistant feature - Single unified window"""
    
    def initWithMainController_(self, main_controller):
        self = objc.super(InterviewAssistantController, self).init()
        if self is None:
            return None
        
        self.main_controller = main_controller
        self.defaults = NSUserDefaults.standardUserDefaults()
        self.app_id = "com.preppro.app"
        
        # Services
        self.llm_service = LLMService()
        self.audio_service = None  # Will be initialized when starting
        
        # Single unified window
        self.main_window = None
        
        # UI Elements
        self.questions_text = None  # Left panel - questions/what's heard
        self.answer_text = None     # Right panel - AI answers
        self.status_label = None
        self.status_dot = None
        self.loading_indicator = None
        self.manual_input = None
        self.privacy_label = None
        
        # Store header references for color updates
        self.questions_header = None
        self.answers_header = None
        
        # State
        self.is_active = False
        self.is_protected = True  # Start in protected mode (hidden from screen share)
        self.current_question = None
        self.question_history = []  # List of questions heard
        self.answer_history = []    # List of (question, answer) tuples
        self.window_alpha = 1.0  # Window transparency
        
        # Use real audio capture by default (set to True for testing without mic)
        self.use_mock_audio = False  # Real audio capture enabled
        
        return self
    
    def _get_ia_color(self, key):
        """Get Interview Assistant color from user defaults or use default"""
        # Check protected vs normal mode defaults
        if key.startswith("IAProt"):
            default_rgb = IA_PROT_DEFAULT_COLORS.get(key, (0.5, 0.5, 0.5))
        else:
            default_rgb = IA_NORM_DEFAULT_COLORS.get(key, (0.5, 0.5, 0.5))
        
        r = self.defaults.floatForKey_(key + "_R")
        if r == 0.0 and self.defaults.objectForKey_(key + "_R") is None:
            r = default_rgb[0]
        
        g = self.defaults.floatForKey_(key + "_G")
        if g == 0.0 and self.defaults.objectForKey_(key + "_G") is None:
            g = default_rgb[1]
        
        b = self.defaults.floatForKey_(key + "_B")
        if b == 0.0 and self.defaults.objectForKey_(key + "_B") is None:
            b = default_rgb[2]
        
        return NSColor.colorWithCalibratedRed_green_blue_alpha_(r, g, b, 1.0)
    
    def _get_current_colors(self):
        """Get colors based on current protection state"""
        if self.is_protected:
            return {
                "window_bg": self._get_ia_color("IAProtWindowBG"),
                "panel_bg": self._get_ia_color("IAProtPanelBG"),
                "text_color": self._get_ia_color("IAProtTextColor"),
                "header_color": self._get_ia_color("IAProtHeaderColor"),
            }
        else:
            return {
                "window_bg": self._get_ia_color("IANormWindowBG"),
                "panel_bg": self._get_ia_color("IANormPanelBG"),
                "text_color": self._get_ia_color("IANormTextColor"),
                "header_color": self._get_ia_color("IANormHeaderColor"),
            }
    
    def start_assistant(self):
        """Start the interview assistant"""
        if self.is_active:
            logger.warning("Interview assistant already active")
            # Just show the window if already active
            if self.main_window:
                self.main_window.makeKeyAndOrderFront_(None)
            return
        
        # Check if LLM is configured
        if not self.llm_service.is_configured():
            self._show_configuration_needed()
            return
        
        logger.info("Starting interview assistant...")
        
        # Initialize audio service
        if self.use_mock_audio:
            self.audio_service = MockAudioCaptureService.alloc().init()
        else:
            self.audio_service = AudioCaptureService.alloc().init()
            
            # Load saved audio device setting
            from Foundation import NSUserDefaults
            defaults = NSUserDefaults.standardUserDefaults()
            saved_device = defaults.integerForKey_("AudioInputDevice")
            has_key = defaults.objectForKey_("AudioInputDevice") is not None
            logger.info(f"Audio device check: saved_device={saved_device}, has_key={has_key}")
            
            if has_key and saved_device > 0:
                self.audio_service.set_input_device(saved_device)
                logger.info(f"✅ Using saved audio device index: {saved_device}")
            else:
                # Use system default (MacBook microphone)
                self.audio_service.set_input_device(0)
                logger.info("📢 Using MacBook Pro Microphone (device 0)")
            
            if not self.audio_service.setup_speech_recognition():
                self._show_microphone_permission_needed()
                return
        
        # Create the unified UI window
        self._create_main_window()
        
        # Set up transcript callback for real-time display
        if hasattr(self.audio_service, 'set_transcript_callback'):
            self.audio_service.set_transcript_callback(self._on_transcript_update)
        
        # Start listening
        success = self.audio_service.start_listening(self._on_question_detected)
        
        if success:
            self.is_active = True
            self._update_status("🎤 Listening...", "green")
            logger.info("Interview assistant started successfully")
        else:
            logger.error("Failed to start audio capture")
            self._update_status("❌ Audio Error", "red")
    
    def stop_assistant(self):
        """Stop the interview assistant"""
        if not self.is_active:
            return
        
        logger.info("Stopping interview assistant...")
        
        if self.audio_service:
            self.audio_service.stop_listening()
            self.audio_service = None
        
        self.is_active = False
        
        if self.status_label:
            self._update_status("⏹ Stopped", "gray")
    
    def toggle_assistant(self):
        """Toggle the interview assistant on/off"""
        if self.is_active:
            self.stop_assistant()
        else:
            self.start_assistant()
    
    def toggleAssistant_(self, sender):
        """Menu item handler - Toggle the interview assistant"""
        self.toggle_assistant()
    
    def windowWillClose_(self, notification):
        """Called when the window is about to close - stop listening"""
        logger.info("Interview Assistant window closing - stopping listener")
        self.stop_assistant()
        self.main_window = None  # Allow recreation next time
    
    def _create_main_window(self):
        """Create the unified interview assistant window with left/right panels"""
        if self.main_window:
            self.main_window.makeKeyAndOrderFront_(None)
            return
        
        # Get colors based on current protection state
        colors = self._get_current_colors()
        
        # Large window for split view: Questions (left) | Answers (right)
        window_width = 900
        window_height = 550
        frame = NSMakeRect(100, 150, window_width, window_height)
        style_mask = NSTitledWindowMask | NSClosableWindowMask | NSResizableWindowMask | NSMiniaturizableWindowMask
        
        self.main_window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            frame, style_mask, NSBackingStoreBuffered, False
        )
        
        self.main_window.setTitle_("Interview Assistant")
        self.main_window.setLevel_(NSFloatingWindowLevel)
        self.main_window.setReleasedWhenClosed_(False)
        self.main_window.setMinSize_(NSMakeSize(700, 400))
        
        # Set screen sharing based on protection state
        if self.is_protected:
            self.main_window.setSharingType_(NSWindowSharingNone)
        else:
            self.main_window.setSharingType_(NSWindowSharingReadOnly)
        
        # Set background color from settings
        self.main_window.setBackgroundColor_(colors["window_bg"])
        
        # Register for window close notification
        NSNotificationCenter.defaultCenter().addObserver_selector_name_object_(
            self,
            "windowWillClose:",
            "NSWindowWillCloseNotification",
            self.main_window
        )
        
        # Content view
        content_view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, window_width, window_height))
        
        # ========== TOP BAR: Status and Controls ==========
        top_bar_y = window_height - 45
        
        # Privacy notice label - synced with main window protection state
        self.privacy_label = NSTextField.alloc().initWithFrame_(NSMakeRect(15, top_bar_y + 5, 300, 18))
        self.privacy_label.setStringValue_("")
        self.privacy_label.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.5, 0.8, 0.5, 1.0))
        self.privacy_label.setBezeled_(False)
        self.privacy_label.setDrawsBackground_(False)
        self.privacy_label.setEditable_(False)
        self.privacy_label.setFont_(NSFont.systemFontOfSize_(10))
        content_view.addSubview_(self.privacy_label)
        
        # Status indicator dot - professional blue-green
        self.status_dot = NSView.alloc().initWithFrame_(NSMakeRect(window_width - 200, top_bar_y + 5, 12, 12))
        self.status_dot.setWantsLayer_(True)
        self.status_dot.layer().setCornerRadius_(6.0)
        from Quartz import CGColorCreateGenericRGB
        self.status_dot.layer().setBackgroundColor_(CGColorCreateGenericRGB(0.2, 0.7, 0.5, 1.0))
        self.status_dot.setAutoresizingMask_(NSViewMinXMargin)
        content_view.addSubview_(self.status_dot)
        
        # Status label
        self.status_label = NSTextField.alloc().initWithFrame_(NSMakeRect(window_width - 180, top_bar_y + 3, 165, 20))
        self.status_label.setStringValue_("Ready")
        self.status_label.setBezeled_(False)
        self.status_label.setDrawsBackground_(False)
        self.status_label.setEditable_(False)
        self.status_label.setFont_(NSFont.systemFontOfSize_(11))
        self.status_label.setTextColor_(colors["text_color"])
        self.status_label.setAutoresizingMask_(NSViewMinXMargin)
        content_view.addSubview_(self.status_label)
        
        # Transparency slider in top bar
        alpha_label = NSTextField.alloc().initWithFrame_(NSMakeRect(window_width - 420, top_bar_y + 5, 60, 18))
        alpha_label.setStringValue_("Opacity:")
        alpha_label.setBezeled_(False)
        alpha_label.setDrawsBackground_(False)
        alpha_label.setEditable_(False)
        alpha_label.setFont_(NSFont.systemFontOfSize_(10))
        alpha_label.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.55, 0.55, 0.60, 1.0))
        alpha_label.setAutoresizingMask_(NSViewMinXMargin)
        content_view.addSubview_(alpha_label)
        
        self.alpha_slider = NSSlider.alloc().initWithFrame_(NSMakeRect(window_width - 360, top_bar_y + 4, 140, 20))
        self.alpha_slider.setMinValue_(0.15)
        self.alpha_slider.setMaxValue_(1.0)
        self.alpha_slider.setDoubleValue_(self.window_alpha)
        self.alpha_slider.setTarget_(self)
        self.alpha_slider.setAction_("alphaSliderChanged:")
        self.alpha_slider.setAutoresizingMask_(NSViewMinXMargin)
        content_view.addSubview_(self.alpha_slider)
        
        # ========== MAIN CONTENT: Left (Questions) | Right (Answers) ==========
        panel_y = 70
        panel_height = window_height - 130
        left_width = 350
        right_width = window_width - left_width - 30  # Margin
        
        # ----- LEFT PANEL: Questions Heard -----
        left_panel_x = 10
        
        # Questions header - clean professional style
        self.questions_header = NSTextField.alloc().initWithFrame_(NSMakeRect(left_panel_x, panel_y + panel_height + 5, left_width, 20))
        self.questions_header.setStringValue_("Questions")
        self.questions_header.setBezeled_(False)
        self.questions_header.setDrawsBackground_(False)
        self.questions_header.setEditable_(False)
        self.questions_header.setFont_(NSFont.boldSystemFontOfSize_(13))
        self.questions_header.setTextColor_(colors["header_color"])
        content_view.addSubview_(self.questions_header)
        
        # Questions scroll view
        questions_scroll = NSScrollView.alloc().initWithFrame_(NSMakeRect(left_panel_x, panel_y, left_width, panel_height))
        questions_scroll.setHasVerticalScroller_(True)
        questions_scroll.setBorderType_(NSTextFieldSquareBezel)
        questions_scroll.setAutoresizingMask_(NSViewHeightSizable | NSViewMaxXMargin)
        
        self.questions_text = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, left_width - 20, panel_height))
        self.questions_text.setFont_(NSFont.systemFontOfSize_(13))
        self.questions_text.setEditable_(False)
        self.questions_text.setSelectable_(True)
        self.questions_text.setBackgroundColor_(colors["panel_bg"])
        self.questions_text.setTextColor_(colors["text_color"])
        self.questions_text.setString_("")
        
        # Enable text wrapping
        self.questions_text.setHorizontallyResizable_(False)
        self.questions_text.setVerticallyResizable_(True)
        self.questions_text.textContainer().setWidthTracksTextView_(True)
        self.questions_text.textContainer().setContainerSize_(NSMakeSize(left_width - 20, 10000000))
        
        questions_scroll.setDocumentView_(self.questions_text)
        content_view.addSubview_(questions_scroll)
        
        # ----- RIGHT PANEL: AI Answers -----
        right_panel_x = left_panel_x + left_width + 10
        
        # Answers header - clean professional style
        self.answers_header = NSTextField.alloc().initWithFrame_(NSMakeRect(right_panel_x, panel_y + panel_height + 5, right_width, 20))
        self.answers_header.setStringValue_("Responses")
        self.answers_header.setBezeled_(False)
        self.answers_header.setDrawsBackground_(False)
        self.answers_header.setEditable_(False)
        self.answers_header.setFont_(NSFont.boldSystemFontOfSize_(13))
        self.answers_header.setTextColor_(colors["header_color"])
        self.answers_header.setAutoresizingMask_(NSViewWidthSizable | NSViewMinXMargin)
        content_view.addSubview_(self.answers_header)
        
        # Loading indicator
        self.loading_indicator = NSProgressIndicator.alloc().initWithFrame_(NSMakeRect(right_panel_x + right_width/2 - 20, panel_y + panel_height/2, 40, 40))
        self.loading_indicator.setStyle_(NSProgressIndicatorSpinningStyle)
        self.loading_indicator.setHidden_(True)
        self.loading_indicator.setAutoresizingMask_(NSViewMinXMargin | NSViewMaxXMargin | NSViewMinYMargin | NSViewMaxYMargin)
        content_view.addSubview_(self.loading_indicator)
        
        # Answers scroll view
        answers_scroll = NSScrollView.alloc().initWithFrame_(NSMakeRect(right_panel_x, panel_y, right_width, panel_height))
        answers_scroll.setHasVerticalScroller_(True)
        answers_scroll.setBorderType_(NSTextFieldSquareBezel)
        answers_scroll.setAutoresizingMask_(NSViewWidthSizable | NSViewHeightSizable | NSViewMinXMargin)
        
        self.answer_text = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, right_width - 20, panel_height))
        self.answer_text.setFont_(NSFont.systemFontOfSize_(14))
        self.answer_text.setEditable_(False)
        self.answer_text.setSelectable_(True)
        self.answer_text.setBackgroundColor_(colors["panel_bg"])
        self.answer_text.setTextColor_(colors["text_color"])
        self.answer_text.setString_("")
        
        # Enable text wrapping
        self.answer_text.setHorizontallyResizable_(False)
        self.answer_text.setVerticallyResizable_(True)
        self.answer_text.textContainer().setWidthTracksTextView_(True)
        self.answer_text.textContainer().setContainerSize_(NSMakeSize(right_width - 20, 10000000))
        
        answers_scroll.setDocumentView_(self.answer_text)
        content_view.addSubview_(answers_scroll)
        
        # ========== BOTTOM BAR: Manual Input and Buttons ==========
        bottom_y = 15
        
        # Manual input label - cleaner style
        input_label = NSTextField.alloc().initWithFrame_(NSMakeRect(10, bottom_y + 32, 200, 18))
        input_label.setStringValue_("Manual Input")
        input_label.setBezeled_(False)
        input_label.setDrawsBackground_(False)
        input_label.setEditable_(False)
        input_label.setFont_(NSFont.systemFontOfSize_(10))
        input_label.setTextColor_(NSColor.colorWithCalibratedRed_green_blue_alpha_(0.55, 0.55, 0.60, 1.0))
        content_view.addSubview_(input_label)
        
        # Manual input field
        self.manual_input = NSTextField.alloc().initWithFrame_(NSMakeRect(10, bottom_y, window_width - 220, 28))
        self.manual_input.setPlaceholderString_("Type or paste question...")
        self.manual_input.setFont_(NSFont.systemFontOfSize_(13))
        self.manual_input.setAutoresizingMask_(NSViewWidthSizable)
        content_view.addSubview_(self.manual_input)
        
        # Ask button - professional style
        ask_button = NSButton.alloc().initWithFrame_(NSMakeRect(window_width - 200, bottom_y - 2, 90, 32))
        ask_button.setTitle_("Submit")
        ask_button.setBezelStyle_(NSBezelStyleRounded)
        ask_button.setTarget_(self)
        ask_button.setAction_("sendManualQuestion:")
        ask_button.setKeyEquivalent_("\r")  # Enter key
        ask_button.setAutoresizingMask_(NSViewMinXMargin)
        content_view.addSubview_(ask_button)
        
        # Clear button
        clear_button = NSButton.alloc().initWithFrame_(NSMakeRect(window_width - 100, bottom_y - 2, 80, 32))
        clear_button.setTitle_("Clear")
        clear_button.setBezelStyle_(NSBezelStyleRounded)
        clear_button.setTarget_(self)
        clear_button.setAction_("clearHistory:")
        clear_button.setAutoresizingMask_(NSViewMinXMargin)
        content_view.addSubview_(clear_button)
        
        self.main_window.setContentView_(content_view)
        self.main_window.makeKeyAndOrderFront_(None)
        logger.info("✓ Interview Assistant unified window created")
    
    def _update_status(self, status, color_name="green"):
        """Update the status label and indicator dot"""
        # Map status messages to cleaner versions
        clean_status = status
        if "🎤" in status:
            clean_status = "Listening"
        elif "⏳" in status or "Processing" in status:
            clean_status = "Processing..."
        elif "🔴" in status or "Error" in status:
            clean_status = "Error"
        elif "⏹" in status or "Stopped" in status:
            clean_status = "Stopped"
        elif "🎧" in status or "Hearing" in status:
            clean_status = "Hearing..."
        
        if self.status_label:
            self.status_label.setStringValue_(clean_status)
        
        if self.status_dot:
            from Quartz import CGColorCreateGenericRGB
            if color_name == "green":
                cg_color = CGColorCreateGenericRGB(0.2, 0.7, 0.5, 1.0)  # Teal green
            elif color_name == "yellow":
                cg_color = CGColorCreateGenericRGB(0.9, 0.7, 0.2, 1.0)  # Amber
            elif color_name == "blue":
                cg_color = CGColorCreateGenericRGB(0.3, 0.55, 0.85, 1.0)  # Blue
            elif color_name == "red":
                cg_color = CGColorCreateGenericRGB(0.85, 0.3, 0.3, 1.0)  # Red
            else:
                cg_color = CGColorCreateGenericRGB(0.5, 0.5, 0.5, 1.0)  # Gray
            self.status_dot.layer().setBackgroundColor_(cg_color)
    
    def alphaSliderChanged_(self, sender):
        """Handle transparency slider change"""
        self.window_alpha = sender.doubleValue()
        if self.main_window:
            self.main_window.setAlphaValue_(self.window_alpha)
    
    def _on_transcript_update(self, transcript, is_final):
        """Called with real-time transcript updates (from background thread)"""
        if not self.is_active:
            return
        
        # Store for main thread
        self._pending_transcript = transcript
        self._pending_is_final = is_final
        
        # Dispatch to main thread
        self.performSelectorOnMainThread_withObject_waitUntilDone_(
            "handleTranscriptOnMainThread:", None, False
        )
    
    def handleTranscriptOnMainThread_(self, obj):
        """Handle transcript update on main thread"""
        transcript = getattr(self, '_pending_transcript', '')
        is_final = getattr(self, '_pending_is_final', False)
        
        if transcript and not is_final:
            self._update_status("🎧 Hearing...", "blue")
        elif is_final:
            self._update_status("🎤 Listening...", "green")
    
    def _on_question_detected(self, question_text):
        """Called when a question is detected from speech (from background thread)"""
        if not self.is_active:
            return
        
        logger.info(f"Question detected: {question_text[:100]}...")
        
        # Store for main thread
        self._pending_question = question_text
        
        # Dispatch to main thread
        self.performSelectorOnMainThread_withObject_waitUntilDone_(
            "handleQuestionOnMainThread:", None, False
        )
    
    def handleQuestionOnMainThread_(self, obj):
        """Handle detected question on main thread"""
        question_text = getattr(self, '_pending_question', '')
        if not question_text:
            return
        
        self.current_question = question_text
        self.question_history.append(question_text)
        
        # Update status
        self._update_status("⏳ Processing...", "yellow")
        
        # Add question to left panel
        self._add_question_to_panel(question_text)
        
        # Show loading
        if self.loading_indicator:
            self.loading_indicator.setHidden_(False)
            self.loading_indicator.startAnimation_(None)
        
        # Get answer from LLM asynchronously
        self.llm_service.get_answer_async(question_text, self._on_answer_received)
    
    def _add_question_to_panel(self, question_text):
        """Add a detected question to the left panel (must be called on main thread)"""
        if not self.questions_text:
            return
        
        timestamp = time.strftime("%H:%M:%S")
        
        current_text = self.questions_text.string()
        
        # Format and add the question - clean style
        question_entry = f"\n[{timestamp}]\n{question_text}\n{'─' * 35}"
        new_text = current_text + question_entry
        
        self.questions_text.setString_(new_text)
        
        # Scroll to bottom
        self.questions_text.scrollRangeToVisible_(
            (len(self.questions_text.string()), 0)
        )
    
    def _on_answer_received(self, success, response):
        """Called when LLM returns an answer (from background thread)"""
        logger.info(f"LLM response received - success: {success}, response length: {len(response) if response else 0}")
        
        # Store results for main thread access
        self._pending_success = success
        self._pending_response = response
        
        # Use performSelectorOnMainThread to schedule UI update
        self.performSelectorOnMainThread_withObject_waitUntilDone_(
            "handleAnswerOnMainThread:", None, False
        )
    
    def handleAnswerOnMainThread_(self, obj):
        """Handle answer on main thread"""
        logger.info("handleAnswerOnMainThread_ called")
        success = getattr(self, '_pending_success', False)
        response = getattr(self, '_pending_response', "No response")
        logger.info(f"Processing answer - success: {success}")
        
        # Hide loading
        if self.loading_indicator:
            self.loading_indicator.stopAnimation_(None)
            self.loading_indicator.setHidden_(True)
        
        if success:
            # Update status
            self._update_status("🎤 Listening...", "green")
            
            # Display answer in right panel
            self._display_answer(self.current_question, response)
            
            # Add to history
            self.answer_history.append((self.current_question, response))
        else:
            self._update_status("❌ Error", "red")
            self._display_answer(self.current_question, f"Error: {response}")
    
    def _display_answer(self, question, answer):
        """Display an answer in the right panel"""
        logger.info(f"_display_answer called - question: {question[:50] if question else 'None'}...")
        
        if not self.answer_text:
            logger.error("answer_text is None!")
            return
        
        # Format the answer
        timestamp = time.strftime("%H:%M:%S")
        
        current_text = self.answer_text.string()
        
        # Format entry - clean professional style
        formatted = f"\n{'─' * 40}\n"
        formatted += f"[{timestamp}]\n\n{answer}\n"
        
        new_text = current_text + formatted
        logger.info(f"Setting answer_text - length: {len(new_text)}")
        self.answer_text.setString_(new_text)
        
        # Scroll to bottom
        self.answer_text.scrollRangeToVisible_(
            (len(self.answer_text.string()), 0)
        )
        logger.info("Answer displayed successfully")
    
    def clearHistory_(self, sender):
        """Clear the answer history and both panels"""
        self.question_history = []
        self.answer_history = []
        
        if self.questions_text:
            self.questions_text.setString_("")
        
        if self.answer_text:
            self.answer_text.setString_("")
        
        self._update_status("Listening", "green")
    
    def sendManualQuestion_(self, sender):
        """Send a manually typed question"""
        question = self.manual_input.stringValue()
        if question and len(question) > 3:
            self._on_question_detected(question)
            self.manual_input.setStringValue_("")
    
    def _show_configuration_needed(self):
        """Show alert that LLM configuration is needed"""
        from AppKit import NSAlert, NSWarningAlertStyle
        
        alert = NSAlert.alloc().init()
        alert.setMessageText_("Configuration Required")
        alert.setInformativeText_(
            "Please configure your LLM provider and API key in Settings before using the Interview Assistant.\n\n"
            "Go to: PrepPro → Settings → LLM Configuration"
        )
        alert.setAlertStyle_(NSWarningAlertStyle)
        alert.addButtonWithTitle_("Open Settings")
        alert.addButtonWithTitle_("Cancel")
        
        response = alert.runModal()
        
        if response == 1000:  # First button
            # Open settings
            if hasattr(self.main_controller, 'settings_controller'):
                self.main_controller.settings_controller.showSettings_(None)
    
    def _show_microphone_permission_needed(self):
        """Show alert about microphone permission"""
        from AppKit import NSAlert, NSWarningAlertStyle
        
        alert = NSAlert.alloc().init()
        alert.setMessageText_("Microphone Access Required")
        alert.setInformativeText_(
            "The Interview Assistant needs microphone access to hear interview questions.\n\n"
            "Please grant microphone permission in System Preferences → Security & Privacy → Microphone"
        )
        alert.setAlertStyle_(NSWarningAlertStyle)
        alert.addButtonWithTitle_("OK")
        alert.runModal()
    
    def update_protection_state(self):
        """Update protection state to match main window - called from main controller"""
        # Sync with main controller's protection state
        if self.main_controller:
            self.is_protected = self.main_controller.is_protected
        
        if self.main_window:
            if self.is_protected:
                self.main_window.setSharingType_(NSWindowSharingNone)
                logger.info("Interview Assistant protection ON - hidden from screen share")
            else:
                self.main_window.setSharingType_(NSWindowSharingReadOnly)
                logger.info("Interview Assistant protection OFF - visible in screen share")
        
        # Update colors
        self._update_colors()
    
    def _update_colors(self):
        """Update all window colors based on current protection state"""
        if not self.main_window:
            return
        
        colors = self._get_current_colors()
        
        # Update window background
        self.main_window.setBackgroundColor_(colors["window_bg"])
        
        # Update panel backgrounds and text colors
        if self.questions_text:
            self.questions_text.setBackgroundColor_(colors["panel_bg"])
            self.questions_text.setTextColor_(colors["text_color"])
        
        if self.answer_text:
            self.answer_text.setBackgroundColor_(colors["panel_bg"])
            self.answer_text.setTextColor_(colors["text_color"])
        
        # Update headers
        if self.questions_header:
            self.questions_header.setTextColor_(colors["header_color"])
        
        if self.answers_header:
            self.answers_header.setTextColor_(colors["header_color"])
        
        # Update status label color
        if self.status_label:
            self.status_label.setTextColor_(colors["text_color"])
        
        # Force redraw
        self.main_window.display()
    
    def apply_settings(self):
        """Apply color settings from user defaults to the Interview Assistant window"""
        if not self.main_window:
            return
        
        try:
            # Use the current protection state colors
            self._update_colors()
            logger.info("Interview Assistant colors updated from settings")
        except Exception as e:
            logger.error(f"Error applying Interview Assistant settings: {e}")
    
    def show_answer_window(self):
        """Show/bring to front the main window"""
        if self.main_window:
            self.main_window.makeKeyAndOrderFront_(None)
        else:
            # If not active, start the assistant
            self.start_assistant()
    
    def hide_answer_window(self):
        """Hide the main window"""
        if self.main_window:
            self.main_window.orderOut_(None)
    
    def toggle_answer_window(self):
        """Toggle main window visibility"""
        if self.main_window and self.main_window.isVisible():
            self.hide_answer_window()
        else:
            self.show_answer_window()
