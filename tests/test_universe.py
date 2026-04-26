"""Universe filter logic tests (no network)."""

from __future__ import annotations

from uspto_office_action_llm.universe import FirmRecord, filter_top_quartile_rd


def _firm(ticker: str, ratio: float | None, sector: str = "Information Technology") -> FirmRecord:
    return FirmRecord(ticker=ticker, name=f"{ticker} CORP", sector=sector,
                      weight_pct=0.1, rd_to_sales=ratio)


def test_quartile_uses_full_universe_denominator() -> None:
    # 8 firms, 4 with positive R&D — top quartile of FULL universe = top 2,
    # NOT top 1 (which would be top quartile of positive-only pool).
    firms = [
        _firm("A", 0.2),
        _firm("B", 0.15),
        _firm("C", 0.1),
        _firm("D", 0.05),
        _firm("E", 0.0),
        _firm("F", None),
        _firm("G", 0.0),
        _firm("H", None),
    ]
    top = filter_top_quartile_rd(firms)
    # 8 // 4 = 2 cutoff
    assert [f.ticker for f in top] == ["A", "B"]


def test_quartile_drops_zero_rd_in_top_cut() -> None:
    # Tiny universe where the top-25% slice would dip into zero territory:
    # only 1 positive-R&D firm out of 4. 4//4=1 cutoff = ["A"], no zero-tail.
    firms = [
        _firm("A", 0.2),
        _firm("B", 0.0),
        _firm("C", None),
        _firm("D", 0.0),
    ]
    top = filter_top_quartile_rd(firms)
    assert [f.ticker for f in top] == ["A"]


def test_quartile_handles_empty() -> None:
    assert filter_top_quartile_rd([]) == []


def test_exclude_sectors() -> None:
    firms = [
        _firm("BANK", 0.1, sector="Financials"),
        _firm("TECH", 0.08, sector="Information Technology"),
        _firm("BIO", 0.5, sector="Health Care"),
        _firm("OIL", 0.0, sector="Energy"),
    ]
    top = filter_top_quartile_rd(firms, exclude_sectors=("Financials", "Energy"))
    # 2 firms remain in pool, top quartile = top 2//4=max(1, 0) = 1
    # By rd_to_sales: BIO (0.5) > TECH (0.08)
    assert [f.ticker for f in top] == ["BIO"]


def test_quartile_orders_by_ratio() -> None:
    firms = [
        _firm("LO", 0.05),
        _firm("MID", 0.15),
        _firm("HI", 0.40),
        _firm("MIDLO", 0.10),
        _firm("HI2", 0.35),
        _firm("LO2", 0.02),
        _firm("LO3", 0.01),
        _firm("Z", 0.0),
    ]
    top = filter_top_quartile_rd(firms)
    # 8//4 = 2 → top 2 by ratio
    assert [f.ticker for f in top] == ["HI", "HI2"]
