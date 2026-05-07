"""
Screen OCR Service

Captures a user-selected region of the screen using macOS's `screencapture`
CLI (interactive mode) and runs OCR using the Vision framework via PyObjC.
No external Python dependencies.
"""

from __future__ import annotations

import logging
import os
import subprocess
import tempfile
import threading

logger = logging.getLogger(__name__)


def capture_region_to_file() -> str | None:
    """Prompt the user to select a screen region and save it to a temp PNG.

    Returns the path to the PNG on success, or None if the user cancelled.
    Uses macOS `screencapture -i` for the familiar crosshair selection UI.
    """
    fd, path = tempfile.mkstemp(prefix="teleporter_ocr_", suffix=".png")
    os.close(fd)
    try:
        # -i interactive, -x no sound, -o no shadow (when a window is clicked)
        result = subprocess.run(
            ["/usr/sbin/screencapture", "-i", "-x", "-o", path],
            check=False,
        )
        if result.returncode != 0:
            logger.info("screencapture returned %s", result.returncode)
        if not os.path.exists(path) or os.path.getsize(path) == 0:
            # User pressed Esc or nothing was captured
            try:
                os.remove(path)
            except OSError:
                pass
            return None
        return path
    except FileNotFoundError:
        logger.error("/usr/sbin/screencapture not found")
        return None


def capture_fullscreen_to_file() -> str | None:
    """Capture the main screen automatically (no user interaction).

    Returns the path to the PNG on success, or None on failure.
    """
    fd, path = tempfile.mkstemp(prefix="teleporter_ocr_full_", suffix=".png")
    os.close(fd)
    try:
        # No -i flag = capture full screen, -x no sound
        result = subprocess.run(
            ["/usr/sbin/screencapture", "-x", path],
            check=False,
        )
        if result.returncode != 0:
            logger.info("screencapture (fullscreen) returned %s", result.returncode)
        if not os.path.exists(path) or os.path.getsize(path) == 0:
            try:
                os.remove(path)
            except OSError:
                pass
            return None
        return path
    except FileNotFoundError:
        logger.error("/usr/sbin/screencapture not found")
        return None


def ocr_image(path: str) -> str:
    """Run Vision OCR on an image file and return recognized text."""
    # Imported here so module can be loaded even if Vision isn't available.
    from Quartz import CGImageSourceCreateWithURL, CGImageSourceCreateImageAtIndex
    from Foundation import NSURL
    from Vision import (
        VNImageRequestHandler,
        VNRecognizeTextRequest,
    )

    url = NSURL.fileURLWithPath_(path)
    source = CGImageSourceCreateWithURL(url, None)
    if source is None:
        raise RuntimeError("Could not load image for OCR.")
    cg_image = CGImageSourceCreateImageAtIndex(source, 0, None)
    if cg_image is None:
        raise RuntimeError("Could not decode captured image.")

    handler = VNImageRequestHandler.alloc().initWithCGImage_options_(cg_image, {})
    request = VNRecognizeTextRequest.alloc().init()
    try:
        # Accurate mode = 1 (VNRequestTextRecognitionLevelAccurate)
        request.setRecognitionLevel_(1)
    except Exception:
        pass
    try:
        request.setUsesLanguageCorrection_(True)
    except Exception:
        pass

    success, error = handler.performRequests_error_([request], None)
    if not success:
        raise RuntimeError(f"OCR failed: {error}")

    results = request.results() or []
    lines: list[str] = []
    for obs in results:
        try:
            candidates = obs.topCandidates_(1)
            if candidates and len(candidates) > 0:
                lines.append(str(candidates[0].string()))
        except Exception as e:
            logger.debug("Skipping OCR observation: %s", e)
    return "\n".join(lines).strip()


def capture_and_ocr() -> str:
    """Full pipeline: prompt for region, OCR, return text.

    Raises RuntimeError on failure; returns empty string if cancelled.
    """
    path = capture_region_to_file()
    if not path:
        return ""
    try:
        text = ocr_image(path)
        return text
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def capture_and_ocr_async(callback) -> None:
    """Run capture+OCR on a background thread.

    callback(success: bool, payload: str) is called with the recognized
    text on success, empty string if cancelled, or error message on failure.
    """
    def _run():
        try:
            text = capture_and_ocr()
            callback(True, text)
        except Exception as e:
            logger.exception("Screen OCR failed")
            callback(False, str(e))

    threading.Thread(target=_run, daemon=True).start()


def capture_fullscreen_and_ocr() -> str:
    """Capture full screen automatically (no selection), then OCR.

    Raises RuntimeError on failure; returns empty string if capture failed.
    """
    path = capture_fullscreen_to_file()
    if not path:
        return ""
    try:
        text = ocr_image(path)
        return text
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def capture_fullscreen_and_ocr_async(callback) -> None:
    """Auto-capture full screen + OCR on a background thread.

    callback(success: bool, payload: str) is called with the recognized
    text on success, empty string if capture failed, or error message on failure.
    """
    def _run():
        try:
            text = capture_fullscreen_and_ocr()
            callback(True, text)
        except Exception as e:
            logger.exception("Fullscreen OCR failed")
            callback(False, str(e))

    threading.Thread(target=_run, daemon=True).start()
