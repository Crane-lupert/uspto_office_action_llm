"""CAR / forward-return tests with synthetic price series (no network)."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import pytest

from uspto_office_action_llm.car import (
    CAREvent,
    HORIZON_TRADING_DAYS,
    compute_forward_returns,
    forward_return_from_prices,
)


def _const_growth_series(start: date, days: int, daily_ret: float = 0.001) -> pd.Series:
    p = 100.0
    out: dict = {}
    cur = start
    added = 0
    while added < days:
        if cur.weekday() < 5:  # Mon-Fri only (rough trading-day proxy)
            out[cur] = p
            p *= 1.0 + daily_ret
            added += 1
        cur = cur + timedelta(days=1)
    return pd.Series(out)


def test_forward_return_zero_growth_zero() -> None:
    s = _const_growth_series(date(2024, 1, 2), 60, daily_ret=0.0)
    r = forward_return_from_prices(s, date(2024, 1, 2), 21)
    assert r == pytest.approx(0.0, abs=1e-12)


def test_forward_return_const_growth_compounds() -> None:
    s = _const_growth_series(date(2024, 1, 2), 60, daily_ret=0.001)
    r = forward_return_from_prices(s, date(2024, 1, 2), 21)
    assert r == pytest.approx((1.001 ** 21) - 1.0, rel=1e-6)


def test_forward_return_event_inside_window() -> None:
    s = _const_growth_series(date(2024, 1, 2), 80, daily_ret=0.002)
    # Pick an event at index 10
    anchor = sorted(s.index)[10]
    r = forward_return_from_prices(s, anchor, 21)
    assert r == pytest.approx((1.002 ** 21) - 1.0, rel=1e-6)


def test_forward_return_missing_anchor_returns_none() -> None:
    s = _const_growth_series(date(2024, 1, 2), 30)
    r = forward_return_from_prices(s, date(2030, 1, 1), 21)
    assert r is None


def test_forward_return_short_window_returns_none() -> None:
    s = _const_growth_series(date(2024, 1, 2), 30)
    r = forward_return_from_prices(s, date(2024, 1, 2), 100)
    assert r is None


def test_compute_forward_returns_groups_by_ticker() -> None:
    calls: list[tuple[str, date, date]] = []

    def fake_loader(ticker: str, start: date, end: date) -> pd.Series:
        calls.append((ticker, start, end))
        return _const_growth_series(start, 350, daily_ret=0.0005)

    events = [
        CAREvent(ticker="AAPL", event_date=date(2024, 3, 15), application_number="A1"),
        CAREvent(ticker="AAPL", event_date=date(2024, 4, 10), application_number="A2"),
        CAREvent(ticker="MSFT", event_date=date(2024, 2, 5), application_number="B1"),
    ]
    out = compute_forward_returns(events, loader=fake_loader)
    # Two unique tickers => two loader calls
    assert len(calls) == 2
    # Every event got every horizon populated
    for e in out:
        for h in HORIZON_TRADING_DAYS:
            assert e.horizons[h] is not None


def test_compute_forward_returns_loader_failure_keeps_event() -> None:
    def boom(ticker: str, start: date, end: date) -> pd.Series:
        raise RuntimeError("simulated fetch failure")

    events = [CAREvent(ticker="X", event_date=date(2024, 3, 15))]
    out = compute_forward_returns(events, loader=boom)
    assert len(out) == 1
    # Horizons stay None
    assert all(v is None for v in out[0].horizons.values())


def test_horizon_keys_canonical() -> None:
    assert set(HORIZON_TRADING_DAYS.keys()) == {"1m", "3m", "6m", "12m"}
