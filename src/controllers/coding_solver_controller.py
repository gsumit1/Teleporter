"""
Coding Solver Controller
Window for generating study-oriented solutions to LeetCode / Codility /
HackerRank-style problems using the configured LLM provider.
"""

import logging

from AppKit import (
    NSWindow, NSView, NSTextField, NSTextView, NSScrollView, NSButton,
    NSPopUpButton, NSSegmentedControl, NSSegmentStyleRounded,
    NSMakeRect, NSFont, NSColor, NSAlert,
    NSTitledWindowMask, NSClosableWindowMask, NSResizableWindowMask,
    NSMiniaturizableWindowMask, NSBackingStoreBuffered, NSFloatingWindowLevel,
    NSBezelStyleRounded, NSTextFieldSquareBezel,
    NSViewWidthSizable, NSViewHeightSizable, NSViewMinYMargin, NSViewMaxYMargin,
    NSViewMinXMargin, NSViewMaxXMargin,
    NSProgressIndicator, NSProgressIndicatorSpinningStyle, NSPasteboard,
    NSPasteboardTypeString,
    NSWindowSharingNone, NSWindowSharingReadOnly,
    NSSlider, NSImage,
)
from Foundation import NSObject, NSMakeSize
import objc

from ..services.coding_solver_service import CodingSolverService
from ..services import screen_ocr_service
from ..constants import (
    PROTECTED_WINDOW_BG, NORMAL_WINDOW_BG,
    PROTECTED_TEXT_BG, NORMAL_TEXT_BG,
)

logger = logging.getLogger(__name__)


TAB_TITLES = ["Approach", "Code", "Complexity", "Walkthrough", "Tests"]


class CodingSolverController(NSObject):
    """Controller for the Coding Problem Solver window."""

    def initWithMainController_(self, main_controller):
        self = objc.super(CodingSolverController, self).init()
        if self is None:
            return None
        self.main_controller = main_controller
        self.service = CodingSolverService()
        self.window = None
        self.problem_view = None
        self.output_view = None
        self.language_popup = None
        self.tabs = None
        self.solve_button = None
        self.spinner = None
        self.status_label = None
        self.current_result = None
        self._cached_colors = {}
        self._window_alpha = 1.0
        return self

    # --- public entry point (menu action) --------------------------------

    def showCodingSolver_(self, sender):
        logger.info("Opening Coding Solver window")
        if self.window is not None:
            try:
                self.window.makeKeyAndOrderFront_(None)
                return
            except Exception:
                self.window = None
        self._create_window()
        self.window.makeKeyAndOrderFront_(None)

    # --- window construction ---------------------------------------------

    @objc.python_method
    def _create_window(self):
        width, height = 900, 640
        frame = NSMakeRect(200, 150, width, height)
        style_mask = (
            NSTitledWindowMask | NSClosableWindowMask
            | NSResizableWindowMask | NSMiniaturizableWindowMask
        )
        self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            frame, style_mask, NSBackingStoreBuffered, False
        )
        self.window.setTitle_("Coding Problem Solver")
        self.window.setLevel_(NSFloatingWindowLevel)
        self.window.setReleasedWhenClosed_(False)
        self.window.setMinSize_(NSMakeSize(720, 500))

        content = self.window.contentView()

        # ---- Top toolbar row -------------------------------------------
        top_y = height - 44
        lang_label = NSTextField.alloc().initWithFrame_(
            NSMakeRect(16, top_y + 6, 80, 20)
        )
        lang_label.setStringValue_("Language:")
        lang_label.setBezeled_(False)
        lang_label.setDrawsBackground_(False)
        lang_label.setEditable_(False)
        lang_label.setAutoresizingMask_(NSViewMinYMargin)
        content.addSubview_(lang_label)

        self.language_popup = NSPopUpButton.alloc().initWithFrame_(
            NSMakeRect(96, top_y + 4, 160, 26)
        )
        for lang in CodingSolverService.SUPPORTED_LANGUAGES:
            self.language_popup.addItemWithTitle_(lang)
        self.language_popup.selectItemWithTitle_("Python")
        self.language_popup.setAutoresizingMask_(NSViewMinYMargin)
        content.addSubview_(self.language_popup)

        paste_btn = NSButton.alloc().initWithFrame_(
            NSMakeRect(270, top_y + 4, 100, 28)
        )
        paste_btn.setTitle_("Paste")
        paste_img = NSImage.imageWithSystemSymbolName_accessibilityDescription_("doc.on.clipboard", "Paste")
        if paste_img:
            paste_btn.setImage_(paste_img)
        paste_btn.setBezelStyle_(NSBezelStyleRounded)
        paste_btn.setTarget_(self)
        paste_btn.setAction_("pasteClipboard:")
        paste_btn.setAutoresizingMask_(NSViewMinYMargin)
        content.addSubview_(paste_btn)

        self.capture_btn = NSButton.alloc().initWithFrame_(
            NSMakeRect(378, top_y + 4, 110, 28)
        )
        self.capture_btn.setTitle_("Capture")
        capture_img = NSImage.imageWithSystemSymbolName_accessibilityDescription_("camera.viewfinder", "Capture")
        if capture_img:
            self.capture_btn.setImage_(capture_img)
        self.capture_btn.setBezelStyle_(NSBezelStyleRounded)
        self.capture_btn.setTarget_(self)
        self.capture_btn.setAction_("captureFromScreen:")
        self.capture_btn.setAutoresizingMask_(NSViewMinYMargin)
        content.addSubview_(self.capture_btn)

        clear_btn = NSButton.alloc().initWithFrame_(
            NSMakeRect(496, top_y + 4, 80, 28)
        )
        clear_btn.setTitle_("Clear")
        clear_btn.setBezelStyle_(NSBezelStyleRounded)
        clear_btn.setTarget_(self)
        clear_btn.setAction_("clearAll:")
        clear_btn.setAutoresizingMask_(NSViewMinYMargin)
        content.addSubview_(clear_btn)

        self.solve_button = NSButton.alloc().initWithFrame_(
            NSMakeRect(width - 130, top_y + 4, 110, 30)
        )
        self.solve_button.setTitle_("Solve")
        self.solve_button.setBezelStyle_(NSBezelStyleRounded)
        self.solve_button.setKeyEquivalent_("\r")
        self.solve_button.setTarget_(self)
        self.solve_button.setAction_("solveProblem:")
        self.solve_button.setAutoresizingMask_(NSViewMinXMargin | NSViewMinYMargin)
        content.addSubview_(self.solve_button)

        self.spinner = NSProgressIndicator.alloc().initWithFrame_(
            NSMakeRect(width - 158, top_y + 10, 20, 20)
        )
        self.spinner.setStyle_(NSProgressIndicatorSpinningStyle)
        self.spinner.setDisplayedWhenStopped_(False)
        self.spinner.setAutoresizingMask_(NSViewMinXMargin | NSViewMinYMargin)
        content.addSubview_(self.spinner)

        # Opacity slider in toolbar row
        alpha_label = NSTextField.alloc().initWithFrame_(
            NSMakeRect(width - 288, top_y + 8, 55, 18)
        )
        alpha_label.setStringValue_("Opacity:")
        alpha_label.setBezeled_(False)
        alpha_label.setDrawsBackground_(False)
        alpha_label.setEditable_(False)
        alpha_label.setFont_(NSFont.systemFontOfSize_(10))
        alpha_label.setTextColor_(NSColor.secondaryLabelColor())
        alpha_label.setAutoresizingMask_(NSViewMinXMargin | NSViewMinYMargin)
        content.addSubview_(alpha_label)

        self.alpha_slider = NSSlider.alloc().initWithFrame_(
            NSMakeRect(width - 233, top_y + 7, 70, 18)
        )
        self.alpha_slider.setMinValue_(0.15)
        self.alpha_slider.setMaxValue_(1.0)
        self.alpha_slider.setDoubleValue_(self._window_alpha)
        self.alpha_slider.setTarget_(self)
        self.alpha_slider.setAction_("alphaSliderChanged:")
        self.alpha_slider.setAutoresizingMask_(NSViewMinXMargin | NSViewMinYMargin)
        content.addSubview_(self.alpha_slider)

        # ---- Problem input -------------------------------------------
        input_label_y = top_y - 34
        input_label = NSTextField.alloc().initWithFrame_(
            NSMakeRect(16, input_label_y, 500, 18)
        )
        input_label.setStringValue_("Problem statement (paste or capture from screen):")
        input_label.setBezeled_(False)
        input_label.setDrawsBackground_(False)
        input_label.setEditable_(False)
        input_label.setTextColor_(NSColor.secondaryLabelColor())
        input_label.setFont_(NSFont.systemFontOfSize_(11))
        input_label.setAutoresizingMask_(NSViewWidthSizable | NSViewMinYMargin)
        content.addSubview_(input_label)

        input_scroll_frame = NSMakeRect(16, input_label_y - 170, width - 32, 162)
        input_scroll = NSScrollView.alloc().initWithFrame_(input_scroll_frame)
        input_scroll.setHasVerticalScroller_(True)
        input_scroll.setBorderType_(2)  # NSBezelBorder
        input_scroll.setAutoresizingMask_(NSViewWidthSizable | NSViewHeightSizable | NSViewMinYMargin)

        self.problem_view = NSTextView.alloc().initWithFrame_(
            NSMakeRect(0, 0, input_scroll_frame.size.width, input_scroll_frame.size.height)
        )
        self.problem_view.setFont_(NSFont.userFixedPitchFontOfSize_(12))
        self.problem_view.setRichText_(False)
        self.problem_view.setAutomaticQuoteSubstitutionEnabled_(False)
        self.problem_view.setAutomaticDashSubstitutionEnabled_(False)
        input_scroll.setDocumentView_(self.problem_view)
        content.addSubview_(input_scroll)

        # ---- Tabs for output -----------------------------------------
        tabs_y = top_y - 240
        self.tabs = NSSegmentedControl.alloc().initWithFrame_(
            NSMakeRect(16, tabs_y, 540, 26)
        )
        self.tabs.setAutoresizingMask_(NSViewWidthSizable | NSViewMinYMargin)
        self.tabs.setSegmentCount_(len(TAB_TITLES))
        for i, title in enumerate(TAB_TITLES):
            self.tabs.setLabel_forSegment_(title, i)
        self.tabs.setSelectedSegment_(0)
        self.tabs.setSegmentStyle_(NSSegmentStyleRounded)
        self.tabs.setTarget_(self)
        self.tabs.setAction_("tabChanged:")
        content.addSubview_(self.tabs)

        self.status_label = NSTextField.alloc().initWithFrame_(
            NSMakeRect(570, tabs_y + 4, width - 586, 18)
        )
        self.status_label.setStringValue_("Ready.")
        self.status_label.setBezeled_(False)
        self.status_label.setDrawsBackground_(False)
        self.status_label.setEditable_(False)
        self.status_label.setTextColor_(NSColor.secondaryLabelColor())
        self.status_label.setFont_(NSFont.systemFontOfSize_(11))
        self.status_label.setAutoresizingMask_(NSViewWidthSizable | NSViewMinYMargin)
        content.addSubview_(self.status_label)

        # ---- Output view ----------------------------------------------
        output_scroll_frame = NSMakeRect(16, 16, width - 32, tabs_y - 24)
        output_scroll = NSScrollView.alloc().initWithFrame_(output_scroll_frame)
        output_scroll.setHasVerticalScroller_(True)
        output_scroll.setBorderType_(2)
        output_scroll.setAutoresizingMask_(NSViewWidthSizable | NSViewHeightSizable)

        self.output_view = NSTextView.alloc().initWithFrame_(
            NSMakeRect(0, 0, output_scroll_frame.size.width, output_scroll_frame.size.height)
        )
        self.output_view.setFont_(NSFont.userFixedPitchFontOfSize_(12))
        self.output_view.setEditable_(False)
        self.output_view.setRichText_(False)
        output_scroll.setDocumentView_(self.output_view)
        content.addSubview_(output_scroll)

        self._render_placeholder()

        # Apply protection + color scheme now that views exist
        self._apply_protection_to_window()

    # --- UI actions -------------------------------------------------------

    def alphaSliderChanged_(self, sender):
        """Handle transparency slider change"""
        self._window_alpha = sender.doubleValue()
        if self.window:
            self.window.setAlphaValue_(self._window_alpha)

    def pasteClipboard_(self, sender):
        pb = NSPasteboard.generalPasteboard()
        text = pb.stringForType_(NSPasteboardTypeString)
        if text:
            self.problem_view.setString_(text)

    def captureFromScreen_(self, sender):
        """Automatically capture the full screen, OCR it, extract the problem
        statement using the LLM, and populate the problem textarea."""
        self._set_busy(True, "Capturing screen...")
        self.capture_btn.setEnabled_(False)
        screen_ocr_service.capture_fullscreen_and_ocr_async(self._on_ocr_complete)

    @objc.python_method
    def _on_ocr_complete(self, success, payload):
        if not success or not payload:
            self._pending_ocr_success = success
            self._pending_ocr_payload = payload
            self.performSelectorOnMainThread_withObject_waitUntilDone_(
                "handleOCRResult:", None, False
            )
            return
        # Use LLM to extract just the problem statement from raw OCR text
        self._extract_problem_with_llm(payload)

    @objc.python_method
    def _extract_problem_with_llm(self, raw_text):
        """Use the configured LLM to extract the coding problem from raw OCR text."""
        import threading

        def _worker():
            try:
                from ..services.llm_service import LLMService
                svc = LLMService()
                if not svc.is_configured():
                    # No LLM configured - fall back to raw text
                    self._pending_ocr_success = True
                    self._pending_ocr_payload = raw_text
                    self.performSelectorOnMainThread_withObject_waitUntilDone_(
                        "handleOCRResult:", None, False
                    )
                    return

                extract_prompt = (
                    "Below is raw OCR text captured from a screen that contains a coding problem "
                    "(e.g. from LeetCode, HackerRank, Codility, or similar). "
                    "Extract ONLY the problem statement including title, description, "
                    "constraints, examples, and input/output format. "
                    "Remove any UI elements, navigation text, ads, unrelated content, "
                    "or website chrome. Return the clean problem statement only, "
                    "preserving its original formatting as much as possible.\n\n"
                    "RAW OCR TEXT:\n"
                    "---\n"
                    f"{raw_text}\n"
                    "---\n\n"
                    "EXTRACTED PROBLEM STATEMENT:"
                )

                success, response = svc.get_answer_raw(extract_prompt,
                    system_prompt="You extract coding problem statements from noisy OCR text. "
                                  "Return only the problem statement, nothing else.")
                if success and response:
                    self._pending_ocr_success = True
                    self._pending_ocr_payload = response.strip()
                else:
                    # Fall back to raw text if LLM fails
                    self._pending_ocr_success = True
                    self._pending_ocr_payload = raw_text
            except Exception as e:
                logger.warning("LLM extraction failed, using raw OCR: %s", e)
                self._pending_ocr_success = True
                self._pending_ocr_payload = raw_text

            self.performSelectorOnMainThread_withObject_waitUntilDone_(
                "handleOCRResult:", None, False
            )

        self.performSelectorOnMainThread_withObject_waitUntilDone_(
            "updateStatusForExtraction:", None, False
        )
        threading.Thread(target=_worker, daemon=True).start()

    def updateStatusForExtraction_(self, _):
        self._set_busy(True, "Extracting problem statement...")

    def handleOCRResult_(self, _):
        success = getattr(self, "_pending_ocr_success", False)
        payload = getattr(self, "_pending_ocr_payload", "")
        self._set_busy(False, "")
        self.capture_btn.setEnabled_(True)
        if not success:
            self._set_status("Capture failed")
            self._alert(f"Could not capture screen:\n\n{payload}")
            return
        if not payload:
            self._set_status("Capture cancelled.")
            return
        # Append to existing problem text if present, else replace
        existing = self.problem_view.string() or ""
        if existing.strip():
            self.problem_view.setString_(existing.rstrip() + "\n\n" + payload)
        else:
            self.problem_view.setString_(payload)
        lines = payload.count("\n") + 1
        self._set_status(f"Captured {lines} line(s) from screen.")

    def clearAll_(self, sender):
        self.problem_view.setString_("")
        self.current_result = None
        self._render_placeholder()
        self._set_status("Cleared.")

    def tabChanged_(self, sender):
        self._render_current_tab()

    def solveProblem_(self, sender):
        problem = self.problem_view.string()
        if not problem or not problem.strip():
            self._alert("Please paste a problem statement first.")
            return

        if not self.service.is_configured():
            self._alert(
                "LLM is not configured. Open 'LLM Settings' from the menu bar to add an API key."
            )
            return

        language = self.language_popup.titleOfSelectedItem() or "Python"
        self._set_busy(True, "Thinking...")

        self.service.solve_async(problem, language, self._on_solve_complete)

    # --- async result handling -------------------------------------------

    @objc.python_method
    def _on_solve_complete(self, success, payload):
        # Bounce to main thread for UI updates. Stash state on self and pass
        # None because PyObjC can't always box arbitrary Python tuples.
        self._pending_success = success
        self._pending_payload = payload
        self.performSelectorOnMainThread_withObject_waitUntilDone_(
            "handleResult:", None, False
        )

    def handleResult_(self, _):
        success = getattr(self, "_pending_success", False)
        payload = getattr(self, "_pending_payload", "Unknown error")
        self._set_busy(False, "")
        if not success:
            self._set_status("Error")
            self._alert(f"Could not generate solution:\n\n{payload}")
            return
        self.current_result = payload
        self._set_status(self._status_summary(payload))
        self._render_current_tab()

    # --- rendering --------------------------------------------------------

    @objc.python_method
    def _render_placeholder(self):
        self.output_view.setString_(
            "Paste a problem statement above, choose a language, and click Solve.\n\n"
            "The solution will include:\n"
            "  • Approach and key insight\n"
            "  • Time / space complexity\n"
            "  • Complete code in your chosen language\n"
            "  • Walkthrough on the example input\n"
            "  • Suggested unit tests\n"
        )

    @objc.python_method
    def _render_current_tab(self):
        if not self.current_result:
            self._render_placeholder()
            return

        idx = self.tabs.selectedSegment()
        r = self.current_result
        is_aptitude = r.get("platform") == "aptitude"

        if is_aptitude and idx != 0:
            self.output_view.setString_(
                "Not applicable for Aptitude Assessment — see the Approach tab for the solution."
            )
            return

        if is_aptitude:
            text = r.get("code", "").strip() or "(no answer provided)"

        elif idx == 0:  # Approach
            parts = []
            if r.get("title"):
                parts.append(f"# {r['title']}")
            meta = []
            if r.get("platform") and r["platform"] != "unknown":
                meta.append(f"platform: {r['platform']}")
            if r.get("difficulty") and r["difficulty"] != "unknown":
                meta.append(f"difficulty: {r['difficulty']}")
            if meta:
                parts.append("(" + ", ".join(meta) + ")")
            parts.append("")
            parts.append("## Approach")
            parts.append(r.get("approach", "").strip() or "(no approach provided)")
            parts.append("")
            parts.append("## Key insight")
            parts.append(r.get("key_insight", "").strip() or "(none)")
            parts.append("")
            parts.append("## Edge cases")
            cases = r.get("edge_cases") or []
            if cases:
                for c in cases:
                        parts.append(f"  • {c}")
                else:
                    parts.append("  (none listed)")
            text = "\n".join(parts)

        elif idx == 1:  # Code
            text = r.get("code", "").strip() or "(no code)"

        elif idx == 2:  # Complexity
            text = (
                f"Time complexity:  {r.get('time_complexity', '?') or '?'}\n"
                f"Space complexity: {r.get('space_complexity', '?') or '?'}\n"
            )

        elif idx == 3:  # Walkthrough
            text = r.get("walkthrough", "").strip() or "(no walkthrough)"

        else:  # Tests
            text = r.get("tests", "").strip() or "(no tests)"

        self.output_view.setString_(text)

    # --- helpers ----------------------------------------------------------

    @objc.python_method
    def _status_summary(self, r):
        bits = []
        if r.get("difficulty") and r["difficulty"] != "unknown":
            bits.append(r["difficulty"])
        if r.get("time_complexity"):
            bits.append(r["time_complexity"])
        return "Solved." if not bits else "Solved — " + ", ".join(bits)

    @objc.python_method
    def _set_busy(self, busy, message):
        if busy:
            self.spinner.startAnimation_(None)
            self.solve_button.setEnabled_(False)
        else:
            self.spinner.stopAnimation_(None)
            self.solve_button.setEnabled_(True)
        if message:
            self._set_status(message)

    @objc.python_method
    def _set_status(self, text):
        if self.status_label:
            self.status_label.setStringValue_(text or "")

    @objc.python_method
    def _alert(self, message):
        alert = NSAlert.alloc().init()
        alert.setMessageText_("Coding Solver")
        alert.setInformativeText_(message)
        alert.runModal()

    # --- screen-capture protection ---------------------------------------

    @objc.python_method
    def _get_cached_color(self, key, r, g, b, a):
        ck = f"{key}_{r}_{g}_{b}_{a}"
        if ck not in self._cached_colors:
            self._cached_colors[ck] = NSColor.colorWithCalibratedRed_green_blue_alpha_(
                r, g, b, a
            )
        return self._cached_colors[ck]

    @objc.python_method
    def _read_color(self, prefix, fallback):
        """Read RGB from user defaults with per-channel fallback, like ContentListController."""
        from Foundation import NSUserDefaults
        defaults = NSUserDefaults.standardUserDefaults()
        channels = []
        for i, suffix in enumerate(("_R", "_G", "_B")):
            key = prefix + suffix
            v = defaults.floatForKey_(key)
            if v == 0.0 and defaults.objectForKey_(key) is None:
                v = fallback[i]
            channels.append(v)
        return channels + [fallback[3]]

    @objc.python_method
    def _apply_protection_to_window(self):
        """Apply the main controller's protection state and color scheme."""
        if not self.window:
            return
        protected = bool(getattr(self.main_controller, "is_protected", False))

        if protected:
            self.window.setSharingType_(NSWindowSharingNone)
            win_rgb = self._read_color("ProtectedWindowBG", PROTECTED_WINDOW_BG)
            text_rgb = self._read_color("ProtectedTextBG", PROTECTED_TEXT_BG)
            tag = "p_solver"
        else:
            self.window.setSharingType_(NSWindowSharingReadOnly)
            win_rgb = self._read_color("NormalWindowBG", NORMAL_WINDOW_BG)
            text_rgb = self._read_color("NormalTextBG", NORMAL_TEXT_BG)
            tag = "n_solver"

        window_color = self._get_cached_color(tag + "_win", *win_rgb)
        text_color = self._get_cached_color(tag + "_text", *text_rgb)

        self.window.setBackgroundColor_(window_color)
        content = self.window.contentView()
        if content is not None:
            try:
                content.setWantsLayer_(True)
                from Quartz import CGColorCreateGenericRGB
                cg_color = CGColorCreateGenericRGB(win_rgb[0], win_rgb[1], win_rgb[2], 1.0)
                content.layer().setBackgroundColor_(cg_color)
            except Exception:
                pass
        for view in (self.problem_view, self.output_view):
            if view is not None:
                try:
                    view.setBackgroundColor_(text_color)
                except Exception:
                    pass

    @objc.python_method
    def update_protection_state(self):
        """Called by MainWindowController when protection is toggled."""
        self._apply_protection_to_window()
