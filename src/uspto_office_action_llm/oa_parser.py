"""USPTO Office Action PDF parser.

Two stages, separately testable:

1. extract_text(pdf_bytes) -> str
   Use pdfplumber first (best for digital-native PDFs the modern PAIR
   serves). Fall back to pypdf when pdfplumber yields nothing or raises
   (older OCR'd / scanned actions).

2. extract_detailed_action(text) -> ParsedAction
   Section anchor on "DETAILED ACTION" / "Detailed Action" heading; if
   missing, fall back to a heuristic that walks from the form-field
   header to the conclusion / signature block. Also tags which 35 USC
   sections (101 / 102 / 103 / 112) are cited and pulls the rough
   per-section snippet for downstream LLM severity classification.

The parser does NOT make LLM calls — it produces structured input that
the Day 4–6 LLM ensemble consumes.
"""

from __future__ import annotations

import io
import logging
import re
from dataclasses import dataclass, field
from typing import Iterable

logger = logging.getLogger(__name__)


# --- Stage 1: bytes -> text ------------------------------------------------- #


def extract_text(pdf_bytes: bytes) -> str:
    """Robust PDF -> text. pdfplumber preferred, pypdf fallback."""
    if not pdf_bytes:
        return ""

    text = ""
    # First try pdfplumber (handles columns and form fields well)
    try:
        import pdfplumber

        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            parts: list[str] = []
            for page in pdf.pages:
                t = page.extract_text() or ""
                if t.strip():
                    parts.append(t)
            text = "\n\n".join(parts)
    except Exception as e:
        logger.warning("pdfplumber failed: %s; falling back to pypdf", e)
        text = ""

    if text.strip():
        return text

    # Fallback: pypdf
    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(pdf_bytes))
        parts = [p.extract_text() or "" for p in reader.pages]
        return "\n\n".join(p for p in parts if p.strip())
    except Exception as e:
        logger.warning("pypdf also failed: %s", e)
        return ""


# --- Stage 2: text -> structured action ------------------------------------- #


# Headings that begin the substantive examiner reasoning. Order matters:
# the first match wins.
DETAILED_ACTION_PATTERNS = (
    r"\bDETAILED\s+ACTION\b",
    r"\bDetailed\s+Action\b",
    r"\bSummary\s+of\s+Office\s+Action\b",
)

# Headings that end the reasoning body.
END_PATTERNS = (
    r"\bConclusion\b",
    r"\bCONCLUSION\b",
    r"^\s*/[^/\n]+/\s*$",  # examiner signature line "/Jane Doe/"
)

# §-tag detection. Conservative — actual examiner phrasing varies.
SECTION_PATTERNS = {
    "101": re.compile(r"35\s*U\.?\s*S\.?\s*C\.?\s*§?\s*101|\bSubject\s+matter\s+eligibility\b", re.IGNORECASE),
    "102": re.compile(r"35\s*U\.?\s*S\.?\s*C\.?\s*§?\s*102|\banticipat", re.IGNORECASE),
    "103": re.compile(r"35\s*U\.?\s*S\.?\s*C\.?\s*§?\s*103|\bobvious", re.IGNORECASE),
    "112": re.compile(r"35\s*U\.?\s*S\.?\s*C\.?\s*§?\s*112|\bindefinit|\bwritten\s+description\b|\benablement\b", re.IGNORECASE),
}

# Final / non-final hint markers. Surfaced into ParsedAction.is_final.
FINAL_HINT = re.compile(r"\bFINAL\s+REJECTION\b|\bFINAL\s+ACTION\b", re.IGNORECASE)
NON_FINAL_HINT = re.compile(r"\bNon[-\s]?Final\s+(Rejection|Action)\b", re.IGNORECASE)


@dataclass
class ParsedAction:
    raw_chars: int
    detailed_text: str
    section_hits: dict[str, int] = field(default_factory=dict)
    section_snippets: dict[str, list[str]] = field(default_factory=dict)
    is_final: bool | None = None
    has_detailed_action_anchor: bool = False


def _find_first(text: str, patterns: Iterable[str]) -> int:
    for pat in patterns:
        m = re.search(pat, text, flags=re.MULTILINE)
        if m:
            return m.start()
    return -1


def _find_first_after(text: str, patterns: Iterable[str], start: int) -> int:
    for pat in patterns:
        m = re.search(pat, text[start:], flags=re.MULTILINE)
        if m:
            return start + m.start()
    return -1


def _section_snippets(text: str, section: str, *, window: int = 600) -> list[str]:
    pat = SECTION_PATTERNS[section]
    out: list[str] = []
    for m in pat.finditer(text):
        s = max(0, m.start() - 200)
        e = min(len(text), m.end() + window)
        snippet = text[s:e].strip()
        out.append(snippet)
        if len(out) >= 5:  # cap per section
            break
    return out


def extract_detailed_action(text: str) -> ParsedAction:
    """Pull the substantive reasoning + tag rejection sections."""
    raw_chars = len(text)
    if not text.strip():
        return ParsedAction(raw_chars=0, detailed_text="")

    start = _find_first(text, DETAILED_ACTION_PATTERNS)
    if start >= 0:
        # End at conclusion / signature, else end-of-text
        end = _find_first_after(text, END_PATTERNS, start + 1)
        body = text[start:end] if end > start else text[start:]
        has_anchor = True
    else:
        # Fallback: drop boilerplate header (first ~600 chars typically
        # form fields + applicant info) and use the rest.
        body = text[600:] if len(text) > 1500 else text
        has_anchor = False

    section_hits: dict[str, int] = {}
    section_snippets: dict[str, list[str]] = {}
    for sec, pat in SECTION_PATTERNS.items():
        hits = list(pat.finditer(body))
        section_hits[sec] = len(hits)
        if hits:
            section_snippets[sec] = _section_snippets(body, sec)

    is_final: bool | None
    # NON_FINAL_HINT must run first: FINAL_HINT's \bFINAL\s+REJECTION\b
    # also matches the substring "Final Rejection" inside "Non-Final
    # Rejection", so the more specific marker takes precedence.
    if NON_FINAL_HINT.search(text):
        is_final = False
    elif FINAL_HINT.search(text):
        is_final = True
    else:
        is_final = None

    return ParsedAction(
        raw_chars=raw_chars,
        detailed_text=body.strip(),
        section_hits=section_hits,
        section_snippets=section_snippets,
        is_final=is_final,
        has_detailed_action_anchor=has_anchor,
    )


def parse_office_action(pdf_bytes: bytes) -> ParsedAction:
    """End-to-end: PDF bytes -> ParsedAction."""
    text = extract_text(pdf_bytes)
    return extract_detailed_action(text)
