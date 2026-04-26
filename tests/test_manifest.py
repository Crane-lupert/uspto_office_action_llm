"""Manifest atomic_write_json + append_jsonl smoke tests."""

from __future__ import annotations

import json

import pytest

from uspto_office_action_llm import manifest as M


def test_atomic_write_json_round_trip(tmp_path) -> None:
    p = tmp_path / "x.json"
    M.atomic_write_json(p, {"a": 1, "b": [2, 3]})
    assert json.loads(p.read_text(encoding="utf-8")) == {"a": 1, "b": [2, 3]}


def test_atomic_write_json_overwrites(tmp_path) -> None:
    p = tmp_path / "x.json"
    M.atomic_write_json(p, {"v": 1})
    M.atomic_write_json(p, {"v": 2})
    assert M.read_json(p) == {"v": 2}


def test_read_json_default_when_missing(tmp_path) -> None:
    p = tmp_path / "missing.json"
    assert M.read_json(p, default={"sentinel": True}) == {"sentinel": True}


def test_append_jsonl_round_trip(tmp_path) -> None:
    p = tmp_path / "y.jsonl"
    M.append_jsonl(p, {"id": "a"})
    M.append_jsonl(p, {"id": "b"})
    rows = list(M.read_jsonl(p))
    assert rows == [{"id": "a"}, {"id": "b"}]


def test_manifest_keys_known() -> None:
    assert "global" in M.MANIFEST_KEYS
    assert "pair_fetch" in M.MANIFEST_KEYS
    assert "severity_classify" in M.MANIFEST_KEYS
    assert "cotropia_incremental" in M.MANIFEST_KEYS


def test_manifest_path_rejects_unknown_key() -> None:
    with pytest.raises(ValueError):
        M.manifest_path("nope")


def test_manifest_path_jsonl_suffix() -> None:
    assert M.manifest_path("pair_fetch", jsonl=True).suffix == ".jsonl"
    assert M.manifest_path("global", jsonl=False).suffix == ".json"
