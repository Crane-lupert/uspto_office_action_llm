"""Gate F (daemon-free) verification.

Asserts at runtime that:
- .claude/settings.json denies SEC EDGAR WebFetch domains
- No portfolio-coordination/sec-data path is referenced from this repo
- No SEC daemon imports leaked into our package

Failure raises GateFViolation. Used in resume.py + tests.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

REQUIRED_SEC_DENIES = {
    "WebFetch(domain:data.sec.gov)",
    "WebFetch(domain:efts.sec.gov)",
    "WebFetch(domain:www.sec.gov)",
}


class GateFViolation(RuntimeError):
    pass


def assert_settings_deny() -> None:
    """settings.json must deny SEC fetch domains."""
    p = REPO_ROOT / ".claude" / "settings.json"
    if not p.exists():
        raise GateFViolation(f"missing {p}")
    cfg = json.loads(p.read_text(encoding="utf-8"))
    denies = set(cfg.get("permissions", {}).get("deny", []))
    missing = REQUIRED_SEC_DENIES - denies
    if missing:
        raise GateFViolation(f"settings.json missing SEC deny entries: {missing}")


def assert_no_sec_imports() -> None:
    """No SEC client / daemon imports inside our package source."""
    pkg_dir = REPO_ROOT / "src" / "uspto_office_action_llm"
    forbidden = ("shared_utils.sec_client", "sec_data", "edgar-raw")
    hits: list[tuple[Path, str]] = []
    for py in pkg_dir.rglob("*.py"):
        if py.name == "daemon_free_check.py":
            continue
        text = py.read_text(encoding="utf-8")
        for token in forbidden:
            if token in text:
                hits.append((py, token))
    if hits:
        raise GateFViolation(f"SEC daemon coupling detected: {hits}")


def verify_all() -> None:
    assert_settings_deny()
    assert_no_sec_imports()


if __name__ == "__main__":
    import sys

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass
    verify_all()
    print("Gate F (daemon-free) OK")
