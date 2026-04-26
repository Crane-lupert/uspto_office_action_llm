"""R&D-intensive Russell 1000 universe construction.

Day 2 deliverable. Two stages:

1. fetch_iwb_holdings()  -> list[FirmRecord] of all 1000-ish IWB constituents
2. fetch_rd_ratio_batch() -> per-ticker R&D / Total Revenue (yfinance, threaded)
3. filter_top_quartile() -> top quartile by R&D/Sales among R1000 (the
   "R&D-intensive" universe Cotropia 2025 implicitly maps to via
   innovation-relevant cross-section).

The output `data/universe_r1000_rd.json` is the canonical Phase-0 universe
for downstream PAIR fetch (Day 3+).

daemon-free: no SEC EDGAR calls. yfinance + ishares.com only.
"""

from __future__ import annotations

import csv
import io
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable, Iterable

import httpx
import yfinance as yf

from .manifest import DATA_DIR, atomic_write_json, read_json

logger = logging.getLogger(__name__)

IWB_HOLDINGS_URL = (
    "https://www.ishares.com/us/products/239707/ishares-russell-1000-etf"
    "/1467271812596.ajax?fileType=csv&fileName=IWB_holdings&dataType=fund"
)

# yfinance reports income-statement rows under various canonical names.
RD_ROW_TOKENS = ("Research Development", "Research And Development")
REV_ROW_TOKENS = ("Total Revenue", "Operating Revenue")


@dataclass
class FirmRecord:
    ticker: str
    name: str
    sector: str
    weight_pct: float
    rd_to_sales: float | None = None
    rd_usd: float | None = None
    revenue_usd: float | None = None
    fiscal_year_end: str | None = None
    error: str | None = None


def fetch_iwb_holdings(
    *, url: str = IWB_HOLDINGS_URL, timeout: float = 60.0
) -> list[FirmRecord]:
    """Download iShares IWB ETF holdings CSV and parse equity rows."""
    headers = {"User-Agent": "uspto_office_action_llm/0.1 (research; daemon-free)"}
    r = httpx.get(url, follow_redirects=True, timeout=timeout, headers=headers)
    r.raise_for_status()
    lines = r.text.splitlines()
    hdr_idx: int | None = None
    for i, ln in enumerate(lines):
        if ln.startswith("Ticker,") and "Name" in ln and "Sector" in ln:
            hdr_idx = i
            break
    if hdr_idx is None:
        raise RuntimeError("IWB CSV header row not found")
    body = "\n".join(lines[hdr_idx:])
    reader = csv.DictReader(io.StringIO(body))
    out: list[FirmRecord] = []
    for row in reader:
        if row.get("Asset Class") != "Equity":
            continue
        ticker = (row.get("Ticker") or "").strip()
        if not ticker or ticker.startswith("-"):
            continue
        weight_str = (row.get("Weight (%)") or "0").replace(",", "")
        try:
            weight = float(weight_str)
        except ValueError:
            weight = 0.0
        out.append(
            FirmRecord(
                ticker=ticker,
                name=(row.get("Name") or "").strip(),
                sector=(row.get("Sector") or "").strip(),
                weight_pct=weight,
            )
        )
    return out


def _ratio_for_ticker(ticker: str) -> tuple[float | None, float | None, float | None, str | None, str | None]:
    """Return (rd_to_sales, rd, revenue, fy_end, error)."""
    try:
        ti = yf.Ticker(ticker)
        fin = ti.financials  # annual; columns sorted newest first
        if fin is None or fin.empty:
            return None, None, None, None, "no-financials"
        idx_strs = [str(i) for i in fin.index.tolist()]
        rd_row = next(
            (orig for orig, s in zip(fin.index.tolist(), idx_strs)
             if any(tok in s for tok in RD_ROW_TOKENS)),
            None,
        )
        rev_row = next(
            (orig for orig, s in zip(fin.index.tolist(), idx_strs)
             if any(tok in s for tok in REV_ROW_TOKENS)),
            None,
        )
        if rev_row is None:
            return None, None, None, None, "no-revenue-row"
        latest_col = fin.columns[0]
        rev = fin.loc[rev_row, latest_col]
        if rev is None or rev != rev or rev == 0:  # NaN or 0
            return None, None, None, str(latest_col)[:10], "zero-revenue"
        rd = None
        if rd_row is not None:
            rd_val = fin.loc[rd_row, latest_col]
            if rd_val is not None and rd_val == rd_val:  # not NaN
                rd = float(rd_val)
        if rd is None:
            return 0.0, 0.0, float(rev), str(latest_col)[:10], "no-rd-row"
        return float(rd) / float(rev), float(rd), float(rev), str(latest_col)[:10], None
    except Exception as e:  # network / parse / rate-limit
        return None, None, None, None, f"err:{type(e).__name__}:{str(e)[:80]}"


def fetch_rd_ratio_batch(
    firms: list[FirmRecord],
    *,
    max_workers: int = 8,
    progress_cb: Callable[[int, int, FirmRecord], None] | None = None,
) -> list[FirmRecord]:
    """Threaded yfinance batch. Mutates and returns the same firms list."""
    total = len(firms)
    completed = 0
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        future_to_firm = {ex.submit(_ratio_for_ticker, f.ticker): f for f in firms}
        for fut in as_completed(future_to_firm):
            f = future_to_firm[fut]
            try:
                ratio, rd, rev, fy, err = fut.result()
                f.rd_to_sales = ratio
                f.rd_usd = rd
                f.revenue_usd = rev
                f.fiscal_year_end = fy
                f.error = err
            except Exception as e:
                f.error = f"future:{type(e).__name__}:{str(e)[:80]}"
            completed += 1
            if progress_cb:
                progress_cb(completed, total, f)
    return firms


def filter_top_quartile_rd(
    firms: list[FirmRecord], *, exclude_sectors: tuple[str, ...] = ()
) -> list[FirmRecord]:
    """Return the R&D-intensive top-quartile of the FULL R1000 universe.

    Cutoff = top 25% of all R1000 firms by R&D/Sales ratio. Firms with
    None or zero R&D rank at the bottom (sorted last) and are
    definitionally excluded from the top quartile. This matches the
    Compustat XRD/SALE top-quartile construction described in the
    reference-validation §4.5.1 (~250 firm). Caller may still drop
    explicit sectors via exclude_sectors.
    """
    pool = [f for f in firms if f.sector not in exclude_sectors]
    if not pool:
        return []

    def _key(f: FirmRecord) -> float:
        return f.rd_to_sales if f.rd_to_sales is not None else 0.0

    pool.sort(key=_key, reverse=True)
    cutoff = max(1, len(pool) // 4)  # top 25% of full R1000
    top = pool[:cutoff]
    # Drop any zero-R&D entries that snuck into the cutoff (only possible
    # if the universe is so small it dips into the zero tail).
    return [f for f in top if _key(f) > 0]


def write_universe(
    firms: list[FirmRecord], path: str | Path | None = None
) -> Path:
    p = Path(path) if path else (DATA_DIR / "universe_r1000_rd.json")
    payload = {
        "schema_version": 1,
        "source": "iShares IWB ETF holdings + yfinance financials",
        "n_firms": len(firms),
        "firms": [asdict(f) for f in firms],
    }
    atomic_write_json(p, payload)
    return p


def load_universe(path: str | Path | None = None) -> list[FirmRecord]:
    p = Path(path) if path else (DATA_DIR / "universe_r1000_rd.json")
    data = read_json(p, default=None)
    if data is None:
        return []
    return [FirmRecord(**rec) for rec in data.get("firms", [])]
