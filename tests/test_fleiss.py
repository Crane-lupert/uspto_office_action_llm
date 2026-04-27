"""Fleiss kappa unit tests against published reference values."""

from __future__ import annotations

import math

import pytest

from uspto_office_action_llm.fleiss import fleiss_kappa, kappa_per_category


def test_perfect_agreement_kappa_one() -> None:
    ratings = [["a", "a", "a"], ["b", "b", "b"], ["c", "c", "c"]]
    assert fleiss_kappa(ratings) == pytest.approx(1.0)


def test_no_agreement_below_zero() -> None:
    # 3 raters, 3 items, all-different per item — chance agreement is
    # 1/3 (3 categories used uniformly), observed agreement is 0.
    ratings = [["a", "b", "c"], ["a", "b", "c"], ["a", "b", "c"]]
    k = fleiss_kappa(ratings)
    # Each rater always picks the same category, so chance agreement
    # = 1.0; observed agreement = 0. Kappa = -inf-ish. Implementation
    # returns 1.0 if P_e == 1 — confirm we don't return that here:
    # categories are 3, p_j = 1/3 each, P_e = 1/3, P_bar = 0.
    assert k == pytest.approx((0.0 - 1 / 3) / (1 - 1 / 3), rel=1e-6)


def test_known_textbook_example() -> None:
    # Fleiss (1971) original example, simplified — 3 raters per item.
    # 4 items, categories {a, b}.
    # Item 1: all 3 say a       agreement 1.0
    # Item 2: 2 a, 1 b          agreement (4-3)/(3*2)=1/6? actually
    #                           Fleiss formula yields 1/3 for 2-of-3.
    # Item 3: 1 a, 2 b
    # Item 4: all 3 say b
    ratings = [
        ["a", "a", "a"],
        ["a", "a", "b"],
        ["a", "b", "b"],
        ["b", "b", "b"],
    ]
    k = fleiss_kappa(ratings)
    # Manual: P_i = [(9-3)/6, (4+1-3)/6, (1+4-3)/6, (9-3)/6] = [1, 1/3, 1/3, 1]
    # P_bar = (1+1/3+1/3+1)/4 = (8/3)/4 = 2/3
    # col totals = a:6, b:6 (out of 12) -> p = [0.5, 0.5]
    # P_e = 0.25 + 0.25 = 0.5
    # kappa = (2/3 - 0.5) / (1 - 0.5) = (1/6) / (1/2) = 1/3
    assert k == pytest.approx(1.0 / 3.0, rel=1e-6)


def test_empty_raises() -> None:
    with pytest.raises(ValueError):
        fleiss_kappa([])


def test_single_rater_raises() -> None:
    with pytest.raises(ValueError):
        fleiss_kappa([["a"]])


def test_unequal_raters_raises() -> None:
    with pytest.raises(ValueError):
        fleiss_kappa([["a", "b"], ["a"]])


def test_kappa_per_category_returns_dict() -> None:
    ratings = [["a", "a", "a"], ["a", "a", "b"], ["b", "b", "b"]]
    k = kappa_per_category(ratings)
    assert set(k.keys()) == {"a", "b"}
    for v in k.values():
        # Values are real numbers (or NaN); just check finite where expected
        assert isinstance(v, float)
