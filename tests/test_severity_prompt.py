"""Severity prompt builder tests."""

from __future__ import annotations

import json

import pytest

from uspto_office_action_llm.severity_prompt import (
    CLASS_2_LABELS,
    CLASS_4_CODES,
    SEVERITY_SCHEMA_VERSION,
    build_prompt,
    messages_for,
)


def test_class_4_codes_canonical() -> None:
    assert CLASS_4_CODES == ("101", "102", "103", "112")


def test_class_2_labels_canonical() -> None:
    assert CLASS_2_LABELS == ("substantive", "procedural")


def test_build_prompt_4class_returns_bundle() -> None:
    b = build_prompt("4class")
    assert b.schema == "4class"
    assert "MPEP §706" in b.system or "MPEP" in b.system
    assert len(b.fewshot) >= 2


def test_build_prompt_2class_returns_bundle() -> None:
    b = build_prompt("2class")
    assert b.schema == "2class"
    assert "substantive" in b.system
    assert "procedural" in b.system


def test_build_prompt_unknown_schema_raises() -> None:
    with pytest.raises(ValueError):
        build_prompt("3class")  # type: ignore[arg-type]


def test_messages_alternates_roles() -> None:
    msgs = messages_for("DETAILED ACTION ... §103 over X.", schema="4class")
    assert msgs[0]["role"] == "system"
    # Few-shot pairs alternate user / assistant
    for i in range(1, len(msgs) - 1):
        if i % 2 == 1:
            assert msgs[i]["role"] == "user"
        else:
            assert msgs[i]["role"] == "assistant"
    assert msgs[-1]["role"] == "user"
    assert "DETAILED ACTION" in msgs[-1]["content"]


def test_fewshot_assistant_outputs_are_valid_json() -> None:
    for schema in ("4class", "2class"):
        b = build_prompt(schema)  # type: ignore[arg-type]
        for _, asst_text in b.fewshot:
            obj = json.loads(asst_text)  # raises on invalid
            assert "schema_version" in obj


def test_fewshot_4class_keys_present() -> None:
    b = build_prompt("4class")
    for _, asst in b.fewshot:
        obj = json.loads(asst)
        for code in CLASS_4_CODES:
            assert code in obj["rejections"]
            assert {"present", "severity", "rationale"} <= set(obj["rejections"][code].keys())


def test_schema_version_string() -> None:
    assert SEVERITY_SCHEMA_VERSION == "v1"
