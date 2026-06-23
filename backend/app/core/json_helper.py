"""
json_helper.py
--------------
Centralised helper for safely parsing Gemini (or any LLM) responses that are
supposed to be JSON but may arrive wrapped in markdown fences, prefixed/suffixed
with explanation text, or containing common syntax quirks (trailing commas,
smart quotes, etc.).

Public API
----------
safe_parse_gemini_json(response_text, fallback_structure=None)
    Clean → parse → fallback.  Never raises.  Always returns a dict.

SUMMARY_FALLBACK
    A ready-made fallback dict for "Generate AI Summary" style calls.
"""

import json
import logging
import re
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Standard fallback for summary-style Gemini calls
# ---------------------------------------------------------------------------
SUMMARY_FALLBACK: Dict[str, Any] = {
    "executive_summary": "",
    "key_findings": [],
    "technical_insights": [],
    "sources": [],
}


# ---------------------------------------------------------------------------
# Internal cleaning helpers
# ---------------------------------------------------------------------------

def _strip_markdown_fences(text: str) -> str:
    """
    Remove ALL occurrences of ```json / ``` fences from the text.
    Handles:
    • ```json ... ```
    • ``` ... ```
    • Fences preceded/followed by whitespace or newlines
    • Windows-style CRLF line endings
    """
    # Normalise line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove ```json ... ``` blocks (non-greedy, DOTALL so . matches newlines)
    text = re.sub(r"```json\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"```\s*", "", text)
    return text


def _extract_json_object(text: str) -> str:
    """
    Find the first '{' and the last '}' in the text and return that slice.
    Falls back to the full text if no braces are found.
    """
    first_brace = text.find("{")
    last_brace = text.rfind("}")

    if first_brace != -1 and last_brace != -1 and last_brace >= first_brace:
        return text[first_brace : last_brace + 1]

    # Might be a JSON array — try [ ... ]
    first_bracket = text.find("[")
    last_bracket = text.rfind("]")
    if first_bracket != -1 and last_bracket != -1 and last_bracket >= first_bracket:
        return text[first_bracket : last_bracket + 1]

    return text


def _fix_smart_quotes(text: str) -> str:
    """
    Replace Unicode "smart" quotes with plain ASCII equivalents so json.loads
    does not choke on them.
    """
    replacements = {
        "\u2018": "'",   # left single quotation mark
        "\u2019": "'",   # right single quotation mark
        "\u201c": '"',   # left double quotation mark
        "\u201d": '"',   # right double quotation mark
        "\u201a": "'",   # single low-9 quotation mark
        "\u201e": '"',   # double low-9 quotation mark
        "\u2032": "'",   # prime
        "\u2033": '"',   # double prime
    }
    for bad, good in replacements.items():
        text = text.replace(bad, good)
    return text


def _remove_trailing_commas(text: str) -> str:
    """
    Remove trailing commas before ] or } to tolerate Gemini's habit of
    generating slightly invalid JSON.
    e.g.  [1, 2, ]  →  [1, 2]
    e.g.  {"a": 1,} →  {"a": 1}
    """
    return re.sub(r",\s*([\]}])", r"\1", text)


def _remove_js_comments(text: str) -> str:
    """
    Strip single-line (// ...) and multi-line (/* ... */) comments that
    Gemini occasionally inserts.
    """
    # Multi-line comments
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    # Single-line comments (only outside strings — best-effort heuristic)
    text = re.sub(r"//[^\n]*", "", text)
    return text


def _clean_response(text: str) -> str:
    """
    Apply all cleaning steps in sequence and return a trimmed string ready
    for json.loads().
    """
    text = _strip_markdown_fences(text)
    text = _fix_smart_quotes(text)
    text = _remove_js_comments(text)
    text = _extract_json_object(text)
    text = text.strip()
    return text


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def safe_parse_gemini_json(
    response_text: str,
    fallback_structure: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Safely clean and parse a JSON response from the Gemini API.

    Strategy (in order):
    1. Clean the raw text (strip fences, smart quotes, comments).
    2. Attempt json.loads() on the cleaned text.
    3. If that fails, also apply trailing-comma removal and retry.
    4. If still failing, log the raw response and return a populated fallback.

    Parameters
    ----------
    response_text : str
        The raw string returned by Gemini / the LLM.
    fallback_structure : dict, optional
        A template dict to return when all parsing attempts fail.
        If it contains any of the keys
        ``executive_summary | notes | summary | response | answer``
        the raw Gemini text will be stored there so the caller still has
        something useful.
        Defaults to ``SUMMARY_FALLBACK`` when None is passed.

    Returns
    -------
    dict
        Parsed JSON dict, or a populated fallback — never raises.
    """
    _fallback = fallback_structure if fallback_structure is not None else dict(SUMMARY_FALLBACK)

    # Guard: non-string / empty input
    if not response_text or not isinstance(response_text, str):
        logger.warning(
            "safe_parse_gemini_json received empty or non-string input; "
            "returning fallback."
        )
        return _populate_fallback(_fallback, "")

    # --- Pass 1: clean then parse ---
    cleaned = _clean_response(response_text)

    try:
        result = json.loads(cleaned)
        if isinstance(result, dict):
            return result
        # Gemini returned a JSON array at top level — wrap it
        if isinstance(result, list):
            logger.warning(
                "Gemini returned a JSON array instead of an object; wrapping."
            )
            return {"items": result}
    except json.JSONDecodeError as exc1:
        logger.warning(
            "Pass 1 JSON parse failed (%s). Attempting trailing-comma fix.", exc1
        )

    # --- Pass 2: remove trailing commas, retry ---
    cleaned_no_commas = _remove_trailing_commas(cleaned)
    try:
        result = json.loads(cleaned_no_commas)
        if isinstance(result, dict):
            return result
        if isinstance(result, list):
            return {"items": result}
    except json.JSONDecodeError as exc2:
        logger.error(
            "Pass 2 JSON parse also failed (%s). "
            "Returning fallback. Raw Gemini response (first 1000 chars): %s",
            exc2,
            response_text[:1000],
        )

    # --- All passes failed — return populated fallback ---
    return _populate_fallback(_fallback, response_text)


def _populate_fallback(
    fallback: Dict[str, Any], raw_text: str
) -> Dict[str, Any]:
    """
    Clone the fallback dict and store ``raw_text`` in the first text-like
    field found, so callers always have something to display.
    """
    result = fallback.copy()
    text_keys = [
        "executive_summary",
        "combined_summary",
        "summary",
        "notes",
        "response",
        "answer",
    ]
    for key in text_keys:
        if key in result:
            result[key] = raw_text
            break
    return result
