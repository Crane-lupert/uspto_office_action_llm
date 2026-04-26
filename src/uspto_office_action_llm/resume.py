"""Resume entry.

Reads data/manifest_global.json, prints the next undone Day-N task and
the relevant manifest tails. Run as:

    python -m uspto_office_action_llm.resume

Day 1 task #2 deliverable. The script is idempotent and read-only —
operators decide which task to advance.
"""

from __future__ import annotations

import sys
from pathlib import Path

from .daemon_free_check import GateFViolation, verify_all
from .manifest import DATA_DIR, MANIFEST_KEYS, manifest_path, read_json, read_jsonl

REPO_ROOT = Path(__file__).resolve().parents[2]


def _fmt_status(label: str, ok: bool, detail: str = "") -> str:
    mark = "OK" if ok else "..."
    return f"  [{mark}] {label}{(' - ' + detail) if detail else ''}"


def _gate_f() -> tuple[bool, str]:
    try:
        verify_all()
        return True, "settings.json SEC denies + no SEC imports"
    except GateFViolation as e:
        return False, f"VIOLATION: {e}"


def _manifest_summary() -> list[str]:
    out: list[str] = []
    g = read_json(manifest_path("global"), default=None)
    if g is None:
        out.append("  global: NOT INITIALIZED (run Day 1 task #2 init)")
        return out
    out.append(f"  global.phase = {g.get('phase')}")
    out.append(f"  global.day = {g.get('day')}")
    out.append(f"  global.current_task = {g.get('current_task')}")
    out.append(f"  global.last_synced = {g.get('last_synced')}")
    out.append(f"  global.daemon_free = {g.get('daemon_free')}")
    return out


def _per_step_progress() -> list[str]:
    out: list[str] = []
    for key in MANIFEST_KEYS:
        if key == "global":
            continue
        p = manifest_path(key, jsonl=True)
        if not p.exists():
            out.append(f"  {key}: empty")
            continue
        n = sum(1 for _ in read_jsonl(p))
        out.append(f"  {key}: {n} records")
    return out


def main() -> int:
    # Windows consoles default to cp949/cp1252; project artifacts contain
    # non-ASCII (em-dashes, korean) so force UTF-8 on stdout/stderr.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass

    print(f"=== uspto_office_action_llm resume @ {REPO_ROOT} ===\n")

    print("[Gate F daemon-free]")
    ok, detail = _gate_f()
    print(_fmt_status("daemon-free", ok, detail))
    if not ok:
        print("\nABORT: Gate F violated. Fix .claude/settings.json before continuing.")
        return 2
    print()

    print("[Manifest global]")
    for line in _manifest_summary():
        print(line)
    print()

    print("[Per-step progress]")
    for line in _per_step_progress():
        print(line)
    print()

    print("[Next action]")
    g = read_json(manifest_path("global"), default=None)
    if g is None:
        print("  -> run Day 1 task #2: bootstrap manifest_global.json")
    else:
        print(f"  -> Day {g.get('day')} : {g.get('current_task')}")
        if g.get("resumable_path"):
            print(f"  -> see {g['resumable_path']} for handoff notes")

    return 0


if __name__ == "__main__":
    sys.exit(main())
