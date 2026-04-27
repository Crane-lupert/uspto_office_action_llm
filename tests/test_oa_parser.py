"""Office Action parser tests.

Stage 2 (text -> ParsedAction) is exercised with synthetic text strings;
stage 1 (bytes -> text) gets a small smoke against a hand-crafted PDF
written via pypdf so we don't ship binary fixtures.
"""

from __future__ import annotations

import io

import pytest

from uspto_office_action_llm.oa_parser import (
    extract_detailed_action,
    extract_text,
    parse_office_action,
    SECTION_PATTERNS,
)


# --- Stage 2 ---------------------------------------------------------------- #


SAMPLE_103 = """
                       UNITED STATES PATENT OFFICE
Office Action
Application No. 17/123,456
Applicant: APPLE INC
Examiner: Jane Doe

DETAILED ACTION

Claims 1-15 are rejected under 35 U.S.C. § 103 as being unpatentable
over Smith et al. (US 9,876,543) in view of Wong (US 10,123,456). It
would have been obvious to one of ordinary skill in the art to combine
the teachings of Smith with the modulation scheme disclosed by Wong.

Claims 16-20 are rejected under 35 U.S.C. § 112(b) as being indefinite.
The phrase "approximately suitable" in claim 16 lacks a clear bound.

Conclusion

This is a Non-Final Rejection.

/Jane Doe/
Primary Examiner
"""

SAMPLE_101_102 = """
DETAILED ACTION

Claims 1-10 are rejected under 35 U.S.C. § 101 because the claimed
invention is directed to an abstract idea without significantly more.

Claims 11-20 are rejected under 35 U.S.C. § 102(a)(1) as anticipated
by Brown (US 8,765,432).

CONCLUSION
This is a FINAL REJECTION.
/John Examiner/
"""

NO_ANCHOR = """
Office Action Summary

Claims 1-5 are rejected under 35 U.S.C. § 103 as being obvious.

Some boilerplate goes here.
"""


def test_extract_section_hits_103_and_112() -> None:
    a = extract_detailed_action(SAMPLE_103)
    assert a.has_detailed_action_anchor
    assert a.section_hits["103"] >= 1
    assert a.section_hits["112"] >= 1
    # 102 should not fire on this sample
    assert a.section_hits["102"] == 0
    # 101 also not present
    assert a.section_hits["101"] == 0


def test_extract_final_flag() -> None:
    assert extract_detailed_action(SAMPLE_103).is_final is False
    assert extract_detailed_action(SAMPLE_101_102).is_final is True


def test_extract_section_snippets_present() -> None:
    a = extract_detailed_action(SAMPLE_101_102)
    assert "101" in a.section_snippets
    assert "102" in a.section_snippets
    assert any("abstract idea" in s for s in a.section_snippets["101"])
    assert any("anticipated" in s.lower() for s in a.section_snippets["102"])


def test_extract_no_anchor_fallback_still_finds_103() -> None:
    a = extract_detailed_action(NO_ANCHOR)
    assert a.has_detailed_action_anchor is False
    # Fallback should still detect the §103 hit when text is short
    # enough that the boilerplate-skip heuristic doesn't drop it.
    # NO_ANCHOR is < 1500 chars so the heuristic keeps the full text.
    assert a.section_hits["103"] >= 1


def test_extract_empty_text() -> None:
    a = extract_detailed_action("")
    assert a.raw_chars == 0
    assert a.detailed_text == ""
    assert a.section_hits == {}


def test_extract_detailed_text_truncated_at_conclusion() -> None:
    a = extract_detailed_action(SAMPLE_103)
    # Body should NOT include the signature line block
    assert "/Jane Doe/" not in a.detailed_text


def test_section_patterns_are_compiled() -> None:
    for code in ("101", "102", "103", "112"):
        assert code in SECTION_PATTERNS


# --- Stage 1 smoke (synthetic PDF) ------------------------------------------ #


def _make_minimal_pdf(text: str) -> bytes:
    """Build a one-page PDF carrying `text` via pypdf."""
    from pypdf import PdfWriter
    from pypdf.generic import (
        ArrayObject,
        DictionaryObject,
        FloatObject,
        NameObject,
        NumberObject,
    )

    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    # pypdf writer doesn't expose direct text drawing in a stable API;
    # the simplest portable smoke is "writer + reader round-trip" of an
    # empty page. We use this to verify Stage 1 doesn't crash on a
    # well-formed empty PDF — separately, real OA PDFs are exercised
    # post-Day-3 ODP key acquisition.
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def test_extract_text_handles_minimal_pdf_without_crashing() -> None:
    pdf = _make_minimal_pdf("smoke")
    result = extract_text(pdf)
    # Empty page is OK; we just want no exception.
    assert isinstance(result, str)


def test_extract_text_empty_bytes() -> None:
    assert extract_text(b"") == ""


def test_parse_office_action_minimal_pdf() -> None:
    pdf = _make_minimal_pdf("noop")
    a = parse_office_action(pdf)
    assert isinstance(a.raw_chars, int)
    assert a.section_hits == {} or all(v == 0 for v in a.section_hits.values())
