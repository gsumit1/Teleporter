"""
Problem Importer Service

Fetches a coding problem statement from a URL (LeetCode, HackerRank,
Codility, or generic) and returns clean plain text suitable for feeding
into the coding solver prompt.

Stdlib only (urllib + html.parser) — no extra dependencies.
"""

from __future__ import annotations

import json
import logging
import re
import threading
from html.parser import HTMLParser
from urllib.parse import urlparse
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)


DEFAULT_TIMEOUT = 15
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0 Safari/537.36"
)


# ---------------------------------------------------------------------------
# HTML -> text
# ---------------------------------------------------------------------------

class _TextExtractor(HTMLParser):
    """Strip HTML tags, preserving block-level line breaks and list bullets."""

    BLOCK_TAGS = {
        "p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6",
        "pre", "section", "article", "header", "footer", "ul", "ol", "table",
    }
    SKIP_TAGS = {"script", "style", "noscript", "svg", "head"}

    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
            return
        if tag == "li":
            self.parts.append("\n  • ")
        elif tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if self._skip_depth:
            return
        self.parts.append(data)

    def get_text(self) -> str:
        raw = "".join(self.parts)
        # Collapse excess whitespace while preserving line breaks.
        lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in raw.splitlines()]
        # Remove runs of >2 blank lines
        out: list[str] = []
        blank = 0
        for ln in lines:
            if not ln:
                blank += 1
                if blank <= 1:
                    out.append("")
            else:
                blank = 0
                out.append(ln)
        return "\n".join(out).strip()


def _html_to_text(html: str) -> str:
    parser = _TextExtractor()
    try:
        parser.feed(html)
    except Exception as e:
        logger.warning("HTML parse error: %s", e)
    return parser.get_text()


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------

def _http_get(url: str, headers: dict | None = None, timeout: int = DEFAULT_TIMEOUT) -> str:
    hdrs = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if headers:
        hdrs.update(headers)
    req = Request(url, headers=hdrs)
    with urlopen(req, timeout=timeout) as resp:
        data = resp.read()
        charset = resp.headers.get_content_charset() or "utf-8"
        return data.decode(charset, errors="replace")


def _http_post_json(url: str, payload: dict, headers: dict | None = None,
                    timeout: int = DEFAULT_TIMEOUT) -> dict:
    hdrs = {
        "User-Agent": USER_AGENT,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if headers:
        hdrs.update(headers)
    body = json.dumps(payload).encode("utf-8")
    req = Request(url, data=body, headers=hdrs, method="POST")
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


# ---------------------------------------------------------------------------
# Platform-specific importers
# ---------------------------------------------------------------------------

def _leetcode_slug(url: str) -> str | None:
    m = re.search(r"/problems/([^/?#]+)", url)
    return m.group(1) if m else None


def _import_leetcode(url: str) -> tuple[str, str]:
    slug = _leetcode_slug(url)
    if not slug:
        raise ValueError("Could not find LeetCode problem slug in URL.")

    query = """
    query questionData($titleSlug: String!) {
      question(titleSlug: $titleSlug) {
        title
        titleSlug
        difficulty
        content
        exampleTestcases
        topicTags { name }
      }
    }
    """
    data = _http_post_json(
        "https://leetcode.com/graphql",
        {"query": query, "variables": {"titleSlug": slug},
         "operationName": "questionData"},
        headers={"Referer": url, "Origin": "https://leetcode.com"},
    )
    q = (data.get("data") or {}).get("question") or {}
    if not q:
        raise ValueError("LeetCode did not return problem data (may require login).")

    title = q.get("title") or slug
    difficulty = q.get("difficulty") or ""
    content_html = q.get("content") or ""
    tags = ", ".join(t["name"] for t in (q.get("topicTags") or []))
    body = _html_to_text(content_html)

    header = [f"{title} (LeetCode)"]
    if difficulty:
        header.append(f"Difficulty: {difficulty}")
    if tags:
        header.append(f"Tags: {tags}")
    text = "\n".join(header) + "\n\n" + body
    if q.get("exampleTestcases"):
        text += "\n\nExample test cases:\n" + q["exampleTestcases"]
    return title, text


def _import_hackerrank(url: str) -> tuple[str, str]:
    m = re.search(r"/challenges/([^/?#]+)", url)
    if not m:
        raise ValueError("Could not find HackerRank challenge slug in URL.")
    slug = m.group(1)
    api = f"https://www.hackerrank.com/rest/contests/master/challenges/{slug}"
    try:
        raw = _http_get(api, headers={"Referer": url})
        payload = json.loads(raw)
    except Exception as e:
        logger.info("HackerRank REST fallback: %s", e)
        return _import_generic(url)

    model = payload.get("model") or {}
    title = model.get("name") or slug
    body_html = model.get("body_html") or model.get("problem_statement") or ""
    body = _html_to_text(body_html)
    difficulty = model.get("difficulty_name") or ""
    header = [f"{title} (HackerRank)"]
    if difficulty:
        header.append(f"Difficulty: {difficulty}")
    return title, "\n".join(header) + "\n\n" + body


def _import_codility(url: str) -> tuple[str, str]:
    # Codility lesson pages are largely SSR-rendered. Fetch HTML and extract
    # the main task-description block when possible.
    html = _http_get(url)
    # Try to isolate the task description container if present.
    m = re.search(
        r'<(?:div|section)[^>]*class="[^"]*task-description[^"]*"[^>]*>(.*?)</(?:div|section)>',
        html, re.DOTALL | re.IGNORECASE,
    )
    fragment = m.group(1) if m else html
    text = _html_to_text(fragment)
    # Try to infer a title from <title>
    title_m = re.search(r"<title>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    title = _html_to_text(title_m.group(1)) if title_m else "Codility Problem"
    return title, f"{title} (Codility)\n\n{text}"


def _import_generic(url: str) -> tuple[str, str]:
    html = _http_get(url)
    title_m = re.search(r"<title>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    title = _html_to_text(title_m.group(1)) if title_m else urlparse(url).netloc
    # Heuristic: prefer <main> or <article> content if available
    main_m = re.search(r"<(main|article)[^>]*>(.*?)</\1>", html,
                       re.DOTALL | re.IGNORECASE)
    fragment = main_m.group(2) if main_m else html
    text = _html_to_text(fragment)
    return title, f"{title}\n\n{text}"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def detect_platform(url: str) -> str:
    host = (urlparse(url).netloc or "").lower()
    if "leetcode." in host:
        return "leetcode"
    if "hackerrank." in host:
        return "hackerrank"
    if "codility." in host:
        return "codility"
    return "generic"


def import_problem(url: str) -> tuple[str, str]:
    """Fetch and clean up a problem statement.

    Returns (title, plain_text). Raises on network / parse errors.
    """
    if not url or not url.strip():
        raise ValueError("URL is empty.")
    url = url.strip()
    if not re.match(r"^https?://", url, re.IGNORECASE):
        url = "https://" + url

    platform = detect_platform(url)
    logger.info("Importing %s problem from %s", platform, url)

    if platform == "leetcode":
        return _import_leetcode(url)
    if platform == "hackerrank":
        return _import_hackerrank(url)
    if platform == "codility":
        return _import_codility(url)
    return _import_generic(url)


def import_problem_async(url: str, callback) -> None:
    """Run import_problem on a background thread.

    callback(success: bool, payload: tuple|str) is invoked with either
    ((title, text)) on success or an error message on failure.
    """
    def _run():
        try:
            result = import_problem(url)
            callback(True, result)
        except Exception as e:
            logger.exception("Problem import failed")
            callback(False, str(e))

    threading.Thread(target=_run, daemon=True).start()
