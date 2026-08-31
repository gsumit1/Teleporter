"""
Coding Solver Service
Generates study-oriented solutions for coding problems (LeetCode, Codility,
HackerRank, etc.) using the configured LLM provider.

Intended for practice and learning only.
"""

import json
import logging
import re
import threading

from .llm_service import LLMService, ANTHROPIC_WORKSPACE_ID

logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """You are an expert competitive-programming tutor helping a student \
study for coding interviews on platforms like LeetCode, Codility, and HackerRank.

Given a problem statement, produce a teaching-quality solution.

You MUST respond with STRICT JSON matching this schema (no markdown, no fences):
{
  "title": string,
  "platform": "leetcode" | "codility" | "hackerrank" | "unknown",
  "difficulty": "easy" | "medium" | "hard" | "unknown",
  "approach": string,            // 3-6 sentences, plain English
  "key_insight": string,         // the one observation that makes it work
  "time_complexity": string,     // e.g. "O(n log n)"
  "space_complexity": string,    // e.g. "O(n)"
  "code": string,                // complete, runnable solution in the requested language
  "walkthrough": string,         // step-by-step trace on the example input
  "edge_cases": [string],
  "tests": string                // additional unit tests the student should run locally
}

Rules:
- Match the required function/class signature implied by the problem when possible.
- Prefer the optimal well-known algorithm; mention simpler alternatives in `approach`.
- Do NOT include markdown fences around the JSON.
- Do NOT add any text before or after the JSON.
"""


USER_PROMPT_TEMPLATE = """Language: {language}

Problem statement:
---
{problem}
---

Respond with the JSON object described in the system prompt.
"""


APTITUDE_SYSTEM_PROMPT = """You are an expert tutor for workplace aptitude / pre-employment \
assessments (similar to CCAT, UCAT, and CBST). These tests measure numerical reasoning, \
verbal reasoning, logical/abstract problem-solving, and attention to detail, usually under \
time pressure.

Given a single aptitude test question (multiple choice or open-ended), solve it correctly \
and explain the reasoning.

You MUST respond with STRICT JSON matching this schema (no markdown, no fences):
{
  "title": string,              // short label, e.g. "Numerical Reasoning" / "Verbal Analogy" / "Attention to Detail"
  "platform": "aptitude",
  "difficulty": "easy" | "medium" | "hard" | "unknown",
  "approach": string,            // 3-6 sentences explaining how to approach this question type
  "key_insight": string,         // the shortcut/trick that solves it fastest
  "time_complexity": string,     // realistic time budget, e.g. "~45 sec"
  "space_complexity": string,    // "N/A"
  "code": string,                // MUST start with a line "Final Answer: <letter/value>" followed by a blank line and the full worked solution
  "walkthrough": string,         // step-by-step trace solving the exact question
  "edge_cases": [string],        // common mistakes/traps test-takers fall for on this question type
  "tests": string                // 1-2 similar practice questions with answers, for extra practice
}

Rules:
- If the question offers multiple-choice options, identify the correct option letter/value explicitly.
- Show your work; do not just state the answer.
- Do NOT include markdown fences around the JSON.
- Do NOT add any text before or after the JSON.
"""

APTITUDE_USER_PROMPT_TEMPLATE = """This is a workplace aptitude / pre-employment assessment \
question (similar to CCAT, UCAT, CBST), measuring math, verbal, and problem-solving skills, \
as well as attention to detail.

Question:
---
{problem}
---

Respond with the JSON object described in the system prompt.
"""


class CodingSolverService:
    """Builds prompts, calls the LLM, and parses structured solutions."""

    APTITUDE_MODE = "Aptitude Assessment"

    SUPPORTED_LANGUAGES = [
        "Python", "Java", "C++", "JavaScript", "TypeScript", "Go", "C#", "Kotlin", "Swift", "Ruby",
        "Aptitude Assessment",
    ]

    def __init__(self, llm_service=None):
        self.llm_service = llm_service or LLMService()

    def is_configured(self):
        return self.llm_service.is_configured()

    def solve_async(self, problem_text, language, callback):
        """Solve in a background thread. callback(success, result_dict_or_error_str)."""
        def worker():
            try:
                result = self.solve(problem_text, language)
                callback(True, result)
            except Exception as exc:
                logger.error("Coding solver failed: %s", exc, exc_info=True)
                callback(False, str(exc))

        thread = threading.Thread(target=worker, daemon=True)
        thread.start()

    def solve(self, problem_text, language):
        """Synchronous solve. Returns parsed dict or raises."""
        problem_text = (problem_text or "").strip()
        if not problem_text:
            raise ValueError("Problem statement is empty.")

        if language == self.APTITUDE_MODE:
            user_prompt = APTITUDE_USER_PROMPT_TEMPLATE.format(problem=problem_text)
            raw = self._call_llm(user_prompt, system_prompt=APTITUDE_SYSTEM_PROMPT)
            return self._parse_json(raw)

        if language not in self.SUPPORTED_LANGUAGES:
            language = "Python"

        user_prompt = USER_PROMPT_TEMPLATE.format(
            language=language, problem=problem_text
        )

        raw = self._call_llm(user_prompt, system_prompt=SYSTEM_PROMPT)
        return self._parse_json(raw)

    # ---- internals -------------------------------------------------------

    def _call_llm(self, user_prompt, system_prompt=SYSTEM_PROMPT):
        """Invoke the configured provider directly with our custom system prompt."""
        import json as _json
        import urllib.request
        import urllib.error

        svc = self.llm_service
        provider = svc.get_provider()
        model = svc.get_model()
        api_key = svc.get_api_key()

        if not api_key:
            raise RuntimeError(
                "LLM API key is not configured. Open LLM Settings to add one."
            )

        provider_info = LLMService.PROVIDERS[provider]
        api_url = provider_info["api_url"]

        try:
            if provider == "anthropic":
                headers = {
                    "Content-Type": "application/json",
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "anthropic-workspace-id": ANTHROPIC_WORKSPACE_ID,
                }
                payload = {
                    "model": model,
                    "max_tokens": 2000,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                }
            else:
                headers = {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                }
                if provider == "openrouter":
                    headers["HTTP-Referer"] = "https://codepro.app"
                    headers["X-Title"] = "CodePro Coding Solver"
                payload = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "max_tokens": 2000,
                    "temperature": 0.2,
                }

            data = _json.dumps(payload).encode("utf-8")

            import time
            import http.client
            last_exc = None
            for attempt in range(3):
                if attempt > 0:
                    time.sleep(2 * attempt)
                    logger.info(f"Retrying LLM call (attempt {attempt + 1})...")
                req = urllib.request.Request(
                    api_url, data=data, headers=headers, method="POST"
                )
                try:
                    with urllib.request.urlopen(req, timeout=90) as response:
                        result = _json.loads(response.read().decode("utf-8"))
                    if provider == "anthropic":
                        return result["content"][0]["text"]
                    return result["choices"][0]["message"]["content"]
                except urllib.error.HTTPError:
                    raise
                except (http.client.RemoteDisconnected, ConnectionResetError, OSError) as e:
                    last_exc = e
                    logger.warning(f"Connection error on attempt {attempt + 1}: {e}")
                    continue
            raise last_exc

        except urllib.error.HTTPError as exc:
            body = ""
            try:
                body = exc.read().decode("utf-8", errors="replace")[:200]
            except Exception:
                pass
            raise RuntimeError(
                f"LLM HTTP {exc.code}: {exc.reason}. {body}".strip()
            ) from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Network error calling LLM: {exc.reason}") from exc

    @staticmethod
    def _parse_json(raw):
        """Extract and parse the JSON object from the LLM response."""
        if not raw:
            raise ValueError("Empty response from LLM.")

        text = raw.strip()

        # Strip ```json ... ``` or ``` ... ``` fences if the model added them
        fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL)
        if fence:
            text = fence.group(1).strip()

        # Find the outermost JSON object if there is any surrounding prose
        if not text.startswith("{"):
            start = text.find("{")
            end = text.rfind("}")
            if start == -1 or end == -1 or end <= start:
                raise ValueError("LLM response did not contain JSON.")
            text = text[start:end + 1]

        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Could not parse LLM JSON: {exc}") from exc

        # Normalize shape so the UI can rely on every field existing
        defaults = {
            "title": "",
            "platform": "unknown",
            "difficulty": "unknown",
            "approach": "",
            "key_insight": "",
            "time_complexity": "",
            "space_complexity": "",
            "code": "",
            "walkthrough": "",
            "edge_cases": [],
            "tests": "",
        }
        for key, default in defaults.items():
            data.setdefault(key, default)
        if not isinstance(data.get("edge_cases"), list):
            data["edge_cases"] = [str(data["edge_cases"])]
        return data
