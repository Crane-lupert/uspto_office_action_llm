"""Day 2 task #1 driver: R&D-intensive R1000 universe build.

Run as:
    python -m uspto_office_action_llm.build_universe

Side effects:
    data/universe_r1000_raw.json    — all IWB holdings + R&D/Sales
    data/universe_r1000_rd.json     — top R&D/Sales quartile (Day 2 deliverable)
    data/manifest_global.json       — current_task / day fields refreshed
"""

from __future__ import annotations

import logging
import sys
import time
from pathlib import Path

from .manifest import DATA_DIR, atomic_write_json, manifest_path, read_json
from .universe import (
    fetch_iwb_holdings,
    fetch_rd_ratio_batch,
    filter_top_quartile_rd,
    write_universe,
)


def _utf8_streams() -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass


def main() -> int:
    _utf8_streams()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    log = logging.getLogger("build_universe")

    log.info("Day 2 universe build starting")

    log.info("Fetching iShares IWB holdings CSV ...")
    t0 = time.monotonic()
    firms = fetch_iwb_holdings()
    log.info("IWB equity rows: %d (%.1fs)", len(firms), time.monotonic() - t0)

    log.info("Fetching R&D/Sales ratios via yfinance (max_workers=8) ...")
    t0 = time.monotonic()
    seen_log_at = {0.1, 0.25, 0.5, 0.75, 0.9}

    def progress(done: int, total: int, _f) -> None:
        frac = done / total
        # log at every ~10%
        for mark in list(seen_log_at):
            if frac >= mark:
                log.info("progress %d/%d (%.0f%%)", done, total, frac * 100)
                seen_log_at.discard(mark)
                break

    fetch_rd_ratio_batch(firms, max_workers=8, progress_cb=progress)
    log.info("yfinance batch done in %.1fs", time.monotonic() - t0)

    raw_path = DATA_DIR / "universe_r1000_raw.json"
    write_universe(firms, raw_path)
    log.info("raw universe -> %s", raw_path)

    n_with_ratio = sum(1 for f in firms if f.rd_to_sales is not None)
    n_positive = sum(1 for f in firms if (f.rd_to_sales or 0) > 0)
    log.info("ratio populated: %d / %d (positive: %d)", n_with_ratio, len(firms), n_positive)

    top = filter_top_quartile_rd(firms)
    log.info("top quartile R&D-intensive: %d firms", len(top))
    if top:
        sample = top[:5]
        for f in sample:
            log.info("  top: %s (%s) rd/sales=%.4f sector=%s",
                     f.ticker, f.name, f.rd_to_sales or 0.0, f.sector)
        # sector distribution
        from collections import Counter
        ctr = Counter(f.sector for f in top)
        log.info("sector dist: %s", dict(ctr))

    final_path = write_universe(top)
    log.info("final universe -> %s", final_path)

    # update manifest_global
    g = read_json(manifest_path("global"), default={})
    g["day"] = 2
    g["current_task"] = "Day 2 universe built — proceed to assignee normalization"
    g["last_synced"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    g["universe_n_firms"] = len(top)
    g["universe_path"] = str(final_path.relative_to(final_path.parents[1]))
    atomic_write_json(manifest_path("global"), g)

    # Phase 0 trigger #1 partial: universe ≥ 200 firm gate
    if len(top) < 200:
        log.warning("Day 2 EOD gate: universe %d < 200 — universe expand or fallback needed", len(top))
        return 1
    log.info("Day 2 EOD gate (universe >= 200 firm): PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
