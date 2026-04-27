"""Fleiss' kappa for inter-rater agreement.

Day 6 (Phase 0 trigger #3) measures 3-vendor κ on the n=20 oracle.
Pure Python — no scipy dependency for this single function.
"""

from __future__ import annotations

from collections import Counter


def fleiss_kappa(ratings: list[list[str]]) -> float:
    """Compute Fleiss' kappa on a list of items, each rated by N raters.

    Args:
        ratings: ratings[i] is the list of category labels assigned by
            each rater to item i. Every item must have the same number
            of raters (Fleiss' assumption), and category labels are
            simple strings.

    Returns:
        kappa in [-1, 1]. 0 = chance agreement; 1 = perfect agreement;
        below 0 = worse than chance.
    """
    n_items = len(ratings)
    if n_items == 0:
        raise ValueError("ratings is empty")
    n_raters = len(ratings[0])
    if n_raters < 2:
        raise ValueError("need >= 2 raters per item")
    for r in ratings:
        if len(r) != n_raters:
            raise ValueError("all items must have the same number of raters")

    categories = sorted({lbl for r in ratings for lbl in r})
    if not categories:
        raise ValueError("no labels found")

    # Count matrix: rows = items, cols = categories
    cat_idx = {c: i for i, c in enumerate(categories)}
    n_cat = len(categories)
    counts: list[list[int]] = [[0] * n_cat for _ in range(n_items)]
    for i, r in enumerate(ratings):
        for lbl in r:
            counts[i][cat_idx[lbl]] += 1

    # P_i — agreement on item i
    P_i = [
        (sum(c * c for c in row) - n_raters) / (n_raters * (n_raters - 1))
        for row in counts
    ]
    # P_bar — mean agreement across items
    P_bar = sum(P_i) / n_items

    # p_j — proportion of all assignments to category j
    total_assignments = n_items * n_raters
    col_totals = [sum(counts[i][j] for i in range(n_items)) for j in range(n_cat)]
    p_j = [tot / total_assignments for tot in col_totals]

    # P_e — chance agreement
    P_e = sum(p * p for p in p_j)

    if P_e >= 1.0:
        return 1.0
    return (P_bar - P_e) / (1.0 - P_e)


def kappa_per_category(ratings: list[list[str]]) -> dict[str, float]:
    """One-vs-rest binary Fleiss kappa per category.

    Useful when the headline 4-class κ < 0.6 — you can tell which
    category drags the agreement down (often the rarest one).
    """
    categories = sorted({lbl for r in ratings for lbl in r})
    out: dict[str, float] = {}
    for cat in categories:
        binary = [
            [(cat if lbl == cat else "_other") for lbl in r] for r in ratings
        ]
        try:
            out[cat] = fleiss_kappa(binary)
        except ValueError:
            out[cat] = float("nan")
    return out
