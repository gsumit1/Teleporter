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
)
from Foundation import NSObject, NSMakeSize
import objc

from ..services.coding_solver_service import CodingSolverService
from ..services import problem_importer_service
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
        content.addSubview_(lang_label)

        self.language_popup = NSPopUpButton.alloc().initWithFrame_(
            NSMakeRect(96, top_y + 4, 160, 26)
        )
        for lang in CodingSolverService.SUPPORTED_LANGUAGES:
            self.language_popup.addItemWithTitle_(lang)
        self.language_popup.selectItemWithTitle_("Python")
        content.addSubview_(self.language_popup)

        paste_btn = NSButton.alloc().initWithFrame_(
            NSMakeRect(270, top_y + 4, 140, 28)
        )
        paste_btn.setTitle_("Paste from Clipboard")
        paste_btn.setBezelStyle_(NSBezelStyleRounded)
        paste_btn.setTarget_(self)
        paste_btn.setAction_("pasteClipboard:")
        content.addSubview_(paste_btn)

        self.capture_btn = NSButton.alloc().initWithFrame_(
            NSMakeRect(418, top_y + 4, 160, 28)
        )
        self.capture_btn.setTitle_("Capture from Screen")
        self.capture_btn.setBezelStyle_(NSBezelStyleRounded)
        self.capture_btn.setTarget_(self)
        self.capture_btn.setAction_("captureFromScreen:")
        content.addSubview_(self.capture_btn)

        clear_btn = NSButton.alloc().initWithFrame_(
            NSMakeRect(586, top_y + 4, 80, 28)
        )
        clear_btn.setTitle_("Clear")
        clear_btn.setBezelStyle_(NSBezelStyleRounded)
        clear_btn.setTarget_(self)
        clear_btn.setAction_("clearAll:")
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

        # ---- URL import row --------------------------------------------
        url_row_y = top_y - 34
        url_label = NSTextField.alloc().initWithFrame_(
            NSMakeRect(16, url_row_y + 6, 40, 20)
        )
        url_label.setStringValue_("URL:")
        url_label.setBezeled_(False)
        url_label.setDrawsBackground_(False)
        url_label.setEditable_(False)
        content.addSubview_(url_label)

        self.url_field = NSTextField.alloc().initWithFrame_(
            NSMakeRect(56, url_row_y + 4, width - 56 - 150 - 16 - 80 - 8 - 8, 24)
        )
        self.url_field.setPlaceholderString_(
            "https://leetcode.com/problems/... or hackerrank/codility URL"
        )
        self.url_field.setEditable_(True)
        self.url_field.setSelectable_(True)
        self.url_field.setBezeled_(True)
        self.url_field.setBezelStyle_(0)  # NSTextFieldSquareBezel
        self.url_field.setDrawsBackground_(True)
        self.url_field.setAllowsEditingTextAttributes_(False)
        self.url_field.setAutoresizingMask_(NSViewWidthSizable | NSViewMinYMargin)
        content.addSubview_(self.url_field)

        # Paste URL helper button (works around apps where ⌘V isn't wired up)
        self.url_paste_button = NSButton.alloc().initWithFrame_(
            NSMakeRect(width - 16 - 150 - 80 - 8, url_row_y + 4, 80, 26)
        )
        self.url_paste_button.setTitle_("Paste URL")
        self.url_paste_button.setBezelStyle_(NSBezelStyleRounded)
        self.url_paste_button.setTarget_(self)
        self.url_paste_button.setAction_("pasteURL:")
        self.url_paste_button.setAutoresizingMask_(NSViewMinXMargin | NSViewMinYMargin)
        content.addSubview_(self.url_paste_button)

        self.import_button = NSButton.alloc().initWithFrame_(
            NSMakeRect(width - 16 - 150, url_row_y + 4, 150, 26)
        )
        self.import_button.setTitle_("Import from URL")
        self.import_button.setBezelStyle_(NSBezelStyleRounded)
        self.import_button.setTarget_(self)
        self.import_button.setAction_("importFromURL:")
        self.import_button.setAutoresizingMask_(NSViewMinXMargin | NSViewMinYMargin)
        content.addSubview_(self.import_button)

        # ---- Problem input -------------------------------------------
        input_label = NSTextField.alloc().initWithFrame_(
            NSMakeRect(16, url_row_y - 24, 500, 18)
        )
        input_label.setStringValue_("Problem statement (paste or import LeetCode / Codility / HackerRank):")
        input_label.setBezeled_(False)
        input_label.setDrawsBackground_(False)
        input_label.setEditable_(False)
        input_label.setTextColor_(NSColor.secondaryLabelColor())
        input_label.setFont_(NSFont.systemFontOfSize_(11))
        content.addSubview_(input_label)

        input_scroll_frame = NSMakeRect(16, url_row_y - 170, width - 32, 142)
        input_scroll = NSScrollView.alloc().initWithFrame_(input_scroll_frame)
        input_scroll.setHasVerticalScroller_(True)
        input_scroll.setBorderType_(2)  # NSBezelBorder
        input_scroll.setAutoresizingMask_(NSViewWidthSizable | NSViewMinYMargin)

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

    def pasteClipboard_(self, sender):
        pb = NSPasteboard.generalPasteboard()
        text = pb.stringForType_(NSPasteboardTypeString)
        if text:
            self.problem_view.setString_(text)
            self._set_status("Pasted from clipboard.")

    def pasteURL_(self, sender):
        pb = NSPasteboard.generalPasteboard()
        text = pb.stringForType_(NSPasteboardTypeString)
        if text:
            self.url_field.setStringValue_(text.strip())
            self._set_status("URL pasted.")

    def captureFromScreen_(self, sender):
        """Hide the window, let the user drag-select a region, OCR it, and
        populate the problem textarea."""
        try:
            if self.window is not None:
                self.window.orderOut_(None)
        except Exception:
            pass
        self._set_busy(True, "Select a region on screen...")
        self.capture_btn.setEnabled_(False)
        screen_ocr_service.capture_and_ocr_async(self._on_ocr_complete)

    @objc.python_method
    def _on_ocr_complete(self, success, payload):
        self._pending_ocr_success = success
        self._pending_ocr_payload = payload
        self.performSelectorOnMainThread_withObject_waitUntilDone_(
            "handleOCRResult:", None, False
        )

    def handleOCRResult_(self, _):
        success = getattr(self, "_pending_ocr_success", False)
        payload = getattr(self, "_pending_ocr_payload", "")
        # Restore window
        try:
            if self.window is not None:
                self.window.makeKeyAndOrderFront_(None)
        except Exception:
            pass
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

    def importFromURL_(self, sender):
        url = self.url_field.stringValue()
        if not url or not url.strip():
            self._alert("Please enter a problem URL (LeetCode, HackerRank, Codility, etc.).")
            return
        platform = problem_importer_service.detect_platform(
            url if url.startswith(("http://", "https://")) else "https://" + url
        )
        self._set_busy(True, f"Fetching from {platform}...")
        self.import_button.setEnabled_(False)
        problem_importer_service.import_problem_async(url, self._on_import_complete)

    @objc.python_method
    def _on_import_complete(self, success, payload):
        self._pending_import_success = success
        self._pending_import_payload = payload
        self.performSelectorOnMainThread_withObject_waitUntilDone_(
            "handleImportResult:", None, False
        )

    def handleImportResult_(self, _):
        success = getattr(self, "_pending_import_success", False)
        payload = getattr(self, "_pending_import_payload", "Unknown error")
        self._set_busy(False, "")
        self.import_button.setEnabled_(True)
        if not success:
            self._set_status("Import failed")
            self._alert(f"Could not import problem:\n\n{payload}")
            return
        title, text = payload
        self.problem_view.setString_(text)
        self._set_status(f"Imported: {title}")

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

        if idx == 0:  # Approach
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
                content.layer().setBackgroundColor_(window_color.CGColor())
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
