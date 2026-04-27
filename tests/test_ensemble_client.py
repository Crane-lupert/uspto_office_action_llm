"""Ensemble client tests — no network. Spend tracker + JSON parser only."""

from __future__ import annotations

import pytest

from uspto_office_action_llm.ensemble_client import (
    SpendTracker,
    VENDORS,
    parse_response_4class,
    request_id,
)


def test_request_id_deterministic() -> None:
    rid1 = request_id(model="m1", schema="4class", text="abc")
    rid2 = request_id(model="m1", schema="4class", text="abc")
    assert rid1 == rid2
    assert len(rid1) == 24


def test_request_id_changes_with_text() -> None:
    rid1 = request_id(model="m1", schema="4class", text="abc")
    rid2 = request_id(model="m1", schema="4class", text="abd")
    assert rid1 != rid2


def test_request_id_changes_with_schema() -> None:
    rid1 = request_id(model="m1", schema="4class", text="abc")
    rid2 = request_id(model="m1", schema="2class", text="abc")
    assert rid1 != rid2


def test_vendors_three_entries() -> None:
    assert len(VENDORS) == 3
    assert any("opus" in v for v in VENDORS)
    assert any("sonnet" in v for v in VENDORS)
    assert any("llama" in v for v in VENDORS)


def test_spend_tracker_caps(tmp_path) -> None:
    s = SpendTracker(_path=tmp_path / "spend.json")
    assert s.total_usd == 0.0
    assert s.reserve(5.0)
    s.record(5.0)
    assert s.total_usd == 5.0
    assert s.remaining() == 30.0
    # Spend up to total cap
    s.record(30.0)
    assert s.total_usd == 35.0
    assert s.reserve(0.01) is False


def test_spend_tracker_persists(tmp_path) -> None:
    p = tmp_path / "spend.json"
    s1 = SpendTracker(_path=p)
    s1.record(7.5)
    s2 = SpendTracker(_path=p)
    assert s2.total_usd == 7.5


def test_parse_response_well_formed() -> None:
    raw = (
        '{"schema_version":"v1","is_final":false,'
        '"rejections":{'
        '"101":{"present":false,"severity":0.0,"rationale":""},'
        '"102":{"present":false,"severity":0.0,"rationale":""},'
        '"103":{"present":true,"severity":0.6,"rationale":"§103 combination"},'
        '"112":{"present":false,"severity":0.0,"rationale":""}'
        "}}"
    )
    parsed = parse_response_4class(raw)
    assert parsed is not None
    assert parsed["is_final"] is False
    assert parsed["rejections"]["103"]["present"]
    assert parsed["rejections"]["103"]["severity"] == 0.6


def test_parse_response_strips_code_fence() -> None:
    raw = '```json\n{"schema_version":"v1","is_final":null,"rejections":{"101":{"present":false,"severity":0,"rationale":""},"102":{"present":false,"severity":0,"rationale":""},"103":{"present":false,"severity":0,"rationale":""},"112":{"present":false,"severity":0,"rationale":""}}}\n```'
    p = parse_response_4class(raw)
    assert p is not None
    assert p["is_final"] is None


def test_parse_response_rejects_garbage() -> None:
    assert parse_response_4class("") is None
    assert parse_response_4class("not json") is None
    assert parse_response_4class('{"foo": 1}') is None  # missing rejections


def test_parse_response_recovers_embedded_json() -> None:
    raw = "Here you go: " + (
        '{"schema_version":"v1","is_final":true,'
        '"rejections":{'
        '"101":{"present":true,"severity":0.5,"rationale":"alice"},'
        '"102":{"present":false,"severity":0,"rationale":""},'
        '"103":{"present":false,"severity":0,"rationale":""},'
        '"112":{"present":false,"severity":0,"rationale":""}'
        "}}"
    ) + " end"
    p = parse_response_4class(raw)
    assert p is not None
    assert p["rejections"]["101"]["present"]
