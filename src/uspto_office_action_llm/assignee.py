"""USPTO assignee text normalization + candidate generation.

For each firm in the R1000 R&D-intensive universe, generate a list of
USPTO-applicant assignee text candidates that the patent-prosecution
record likely uses. The legal name returned by yfinance / iShares is
typically uppercase + abbreviation-heavy ("APPLE INC"); USPTO assignees
appear in many casings ("Apple Inc.", "Apple Inc", "Apple, Inc.") plus
subsidiary brands.

Subsidiary parent rollup is a Day-3 task — at Day 2 we just enumerate
the most-likely textual variants of the parent name itself. The match
attempt against actual USPTO assignees happens at fetch time.

This module is search-key construction only; no network calls.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from .manifest import DATA_DIR, atomic_write_json, read_json
from .universe import FirmRecord, load_universe

# Common corporate-suffix tokens — keep a unified normalized variant
# without them, plus the original.
SUFFIX_PATTERNS = (
    r"\bINC\.?\b",
    r"\bINCORPORATED\b",
    r"\bCORP\.?\b",
    r"\bCORPORATION\b",
    r"\bLTD\.?\b",
    r"\bLIMITED\b",
    r"\bLLC\b",
    r"\bL\.L\.C\.\b",
    r"\bCO\.?\b",
    r"\bCOMPANY\b",
    r"\bHOLDINGS\b",
    r"\bGROUP\b",
    r"\bPLC\b",
    r"\bSA\b",
    r"\bAG\b",
    r"\bN\.V\.\b",
    r"\bNV\b",
    r"\bSE\b",
    r"\bCLASS [A-Z]\b",
    r"\bCL\.? [A-Z]\b",
)

_SUFFIX_RE = re.compile("|".join(SUFFIX_PATTERNS), flags=re.IGNORECASE)
_PUNCT_RE = re.compile(r"[,.()/]")
_WS_RE = re.compile(r"\s+")


@dataclass
class AssigneeCandidates:
    ticker: str
    legal_name: str
    base: str  # canonical lowered form
    candidates: list[str] = field(default_factory=list)


def strip_suffixes(name: str) -> str:
    """Remove common corporate suffixes; return trimmed lowered base."""
    s = _PUNCT_RE.sub(" ", name)
    s = _SUFFIX_RE.sub(" ", s)
    s = _WS_RE.sub(" ", s).strip()
    return s.lower()


def name_variants(name: str) -> list[str]:
    """Generate a small set of likely USPTO assignee text variants.

    The goal is recall, not precision — actual matching happens against
    real PAIR responses with a fuzzy comparator.
    """
    if not name:
        return []
    base = strip_suffixes(name)
    if not base:
        return [name.strip()]

    title = " ".join(w.capitalize() for w in base.split())
    upper = base.upper()

    out: list[str] = []
    seen: set[str] = set()

    def add(s: str) -> None:
        s = s.strip()
        if s and s.lower() not in seen:
            out.append(s)
            seen.add(s.lower())

    # 1. Original (preserve original casing)
    add(name.strip())
    # 2. Title-cased base
    add(title)
    # 3. Upper-cased base
    add(upper)
    # 4. Title-cased base + common suffixes
    for suf in ("Inc.", "Inc", "Corp.", "Corporation", "Ltd.", "Holdings", "Group"):
        add(f"{title} {suf}")
    # 5. Upper-cased base + common suffixes
    for suf in ("INC", "INC.", "CORP", "CORP.", "CORPORATION"):
        add(f"{upper} {suf}")
    return out


def build_candidates(universe: Iterable[FirmRecord]) -> list[AssigneeCandidates]:
    out: list[AssigneeCandidates] = []
    for f in universe:
        out.append(
            AssigneeCandidates(
                ticker=f.ticker,
                legal_name=f.name,
                base=strip_suffixes(f.name),
                candidates=name_variants(f.name),
            )
        )
    return out


def write_candidates(
    candidates: list[AssigneeCandidates], path: str | Path | None = None
) -> Path:
    p = Path(path) if path else (DATA_DIR / "assignee_candidates.json")
    payload = {
        "schema_version": 1,
        "n_firms": len(candidates),
        "n_total_candidates": sum(len(c.candidates) for c in candidates),
        "firms": [
            {
                "ticker": c.ticker,
                "legal_name": c.legal_name,
                "base": c.base,
                "candidates": c.candidates,
            }
            for c in candidates
        ],
    }
    atomic_write_json(p, payload)
    return p


def main() -> int:
    import sys

    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass

    universe = load_universe()
    if not universe:
        print("ERROR: universe_r1000_rd.json missing; run build_universe first")
        return 2
    cands = build_candidates(universe)
    p = write_candidates(cands)
    n_total = sum(len(c.candidates) for c in cands)
    print(f"firms: {len(cands)}")
    print(f"total candidates: {n_total} (avg {n_total / max(1, len(cands)):.1f}/firm)")
    print(f"output: {p}")
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
