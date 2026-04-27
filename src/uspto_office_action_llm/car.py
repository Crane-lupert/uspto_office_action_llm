"""Forward (cumulative abnormal) returns for office-action events.

Day 5 minimum-viable:
- Fetch daily adjusted-close prices via yfinance for the (ticker, event)
  set returned by the fetch_driver.
- Compute *raw* forward returns at horizons [1m, 3m, 6m, 12m] using
  trading-day windows (~21 / 63 / 126 / 252).
- Cache per-ticker price history so multiple events on the same ticker
  share the download.

FF5+momentum adjustment is a Phase-1 Day-18 rigor task — kept out of
this module to avoid premature dependence on the Kenneth French
factor file. The function `forward_return_from_prices` is pure +
testable; the yfinance loader is wrapped behind an injectable
PriceLoader so unit tests don't hit the network.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Callable, Iterable, Mapping

import pandas as pd

from .manifest import DATA_DIR

logger = logging.getLogger(__name__)

# Trading-day approximations.
HORIZON_TRADING_DAYS = {
    "1m": 21,
    "3m": 63,
    "6m": 126,
    "12m": 252,
}


@dataclass
class CAREvent:
    ticker: str
    event_date: date  # mailing date of the office action
    application_number: str | None = None
    horizons: dict[str, float | None] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.horizons is None:
            self.horizons = {h: None for h in HORIZON_TRADING_DAYS}


PriceLoader = Callable[[str, date, date], pd.Series]


def yfinance_price_loader(ticker: str, start: date, end: date) -> pd.Series:
    """yfinance daily adjusted-close. Returns a Series indexed by date."""
    import yfinance as yf

    df = yf.download(
        ticker,
        start=start.isoformat(),
        end=(end + timedelta(days=1)).isoformat(),
        progress=False,
        auto_adjust=True,
        threads=False,
    )
    if df is None or df.empty:
        return pd.Series(dtype=float)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    s = df["Close"] if "Close" in df else df.iloc[:, 0]
    s.index = pd.to_datetime(s.index).date  # plain date keys
    return s


def forward_return_from_prices(
    prices: pd.Series, event_date: date, horizon_days: int
) -> float | None:
    """Return P(t+h) / P(t) - 1 using trading-day offsets.

    P(t) = first price at or after event_date.
    P(t+h) = price `horizon_days` rows later in the sorted series.
    Return None if either anchor is missing.
    """
    if prices.empty:
        return None
    s = prices.sort_index()
    # First trading-day at or after the event
    after = s[s.index >= event_date]
    if after.empty:
        return None
    p0 = float(after.iloc[0])
    # Skip ahead horizon_days rows
    if len(after) <= horizon_days:
        return None
    p1 = float(after.iloc[horizon_days])
    if p0 <= 0:
        return None
    return p1 / p0 - 1.0


def compute_forward_returns(
    events: Iterable[CAREvent],
    *,
    loader: PriceLoader = yfinance_price_loader,
    horizons: Mapping[str, int] = HORIZON_TRADING_DAYS,
    pad_days_before: int = 5,
    pad_days_after_max_horizon: int = 30,
) -> list[CAREvent]:
    """Populate `event.horizons[h]` for each event.

    One yfinance download per ticker, regardless of how many events
    that ticker has — events are grouped by ticker first.
    """
    by_ticker: dict[str, list[CAREvent]] = {}
    for e in events:
        by_ticker.setdefault(e.ticker, []).append(e)

    max_h = max(horizons.values())
    pad_after_days = max_h + pad_days_after_max_horizon

    out: list[CAREvent] = []
    for ticker, ev_list in by_ticker.items():
        start = min(e.event_date for e in ev_list) - timedelta(days=pad_days_before)
        end = max(e.event_date for e in ev_list) + timedelta(
            days=int(pad_after_days * 1.6)  # calendar slack on top of trading days
        )
        try:
            prices = loader(ticker, start, end)
        except Exception as exc:
            logger.warning("price load failed for %s: %s", ticker, exc)
            for e in ev_list:
                out.append(e)  # all horizons remain None
            continue

        for e in ev_list:
            for hkey, hdays in horizons.items():
                e.horizons[hkey] = forward_return_from_prices(prices, e.event_date, hdays)
            out.append(e)

    return out
