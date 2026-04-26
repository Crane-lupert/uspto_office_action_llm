"""Assignee text normalization tests."""

from __future__ import annotations

from uspto_office_action_llm.assignee import (
    AssigneeCandidates,
    build_candidates,
    name_variants,
    strip_suffixes,
)
from uspto_office_action_llm.universe import FirmRecord


def test_strip_suffixes_apple() -> None:
    assert strip_suffixes("APPLE INC") == "apple"
    assert strip_suffixes("Apple Inc.") == "apple"
    assert strip_suffixes("APPLE INC.") == "apple"


def test_strip_suffixes_alphabet_class() -> None:
    # iShares CSV uses "ALPHABET INC CLASS A" form
    assert strip_suffixes("ALPHABET INC CLASS A") == "alphabet"


def test_strip_suffixes_keeps_distinguishing_words() -> None:
    assert strip_suffixes("BANK OF AMERICA CORP") == "bank of america"
    assert strip_suffixes("JOHNSON & JOHNSON") == "johnson & johnson"


def test_name_variants_includes_original_and_titlecased() -> None:
    v = name_variants("APPLE INC")
    lows = {x.lower() for x in v}
    assert "apple inc" in lows
    assert "apple" in lows
    assert "apple inc." in lows
    assert "apple corporation" in lows


def test_name_variants_empty() -> None:
    assert name_variants("") == []


def test_name_variants_dedup() -> None:
    v = name_variants("APPLE INC.")
    # No duplicates (case-insensitive)
    lows = [x.lower() for x in v]
    assert len(lows) == len(set(lows))


def test_build_candidates_uses_universe() -> None:
    universe = [
        FirmRecord(ticker="AAPL", name="APPLE INC", sector="IT",
                   weight_pct=0.5, rd_to_sales=0.08),
        FirmRecord(ticker="MSFT", name="MICROSOFT CORP", sector="IT",
                   weight_pct=0.4, rd_to_sales=0.12),
    ]
    cands = build_candidates(universe)
    assert len(cands) == 2
    assert cands[0].ticker == "AAPL"
    assert cands[0].base == "apple"
    assert cands[1].base == "microsoft"
    assert all(len(c.candidates) >= 3 for c in cands)
