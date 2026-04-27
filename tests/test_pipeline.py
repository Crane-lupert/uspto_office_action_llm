"""Pipeline orchestrator tests with mocked PAIR + Ensemble (no network)."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from uspto_office_action_llm.ensemble_client import LLMResponse
from uspto_office_action_llm.pipeline import (
    _aggregate_severity,
    run_one_application,
    run_pipeline,
)
from uspto_office_action_llm.fetch_driver import FetchPlan


# --- Aggregator pure-function tests ----------------------------------------- #


def _resp(raw: str) -> LLMResponse:
    return LLMResponse(
        model="m", schema="4class", request_id="r", raw_json=raw, usd=0.0, latency_s=0.0
    )


def _make_resp(s101=0.0, s102=0.0, s103=0.0, s112=0.0) -> LLMResponse:
    raw = (
        '{"schema_version":"v1","is_final":false,"rejections":{'
        f'"101":{{"present":{str(s101>0).lower()},"severity":{s101},"rationale":""}},'
        f'"102":{{"present":{str(s102>0).lower()},"severity":{s102},"rationale":""}},'
        f'"103":{{"present":{str(s103>0).lower()},"severity":{s103},"rationale":""}},'
        f'"112":{{"present":{str(s112>0).lower()},"severity":{s112},"rationale":""}}'
        "}}"
    )
    return _resp(raw)


def test_aggregate_median_per_class() -> None:
    rs = [_make_resp(s103=0.4), _make_resp(s103=0.6), _make_resp(s103=0.5)]
    per_class, headline = _aggregate_severity(rs)
    assert per_class["103"] == pytest.approx(0.5)
    assert per_class["101"] == 0.0
    assert headline == pytest.approx(0.5)


def test_aggregate_handles_empty_responses() -> None:
    per_class, headline = _aggregate_severity([])
    assert per_class == {}
    assert headline is None


def test_aggregate_skips_errored_response() -> None:
    err = LLMResponse(model="m", schema="4class", request_id="r",
                      raw_json="", usd=0.0, latency_s=0.0, error="status:500:..")
    rs = [err, _make_resp(s103=0.7)]
    per_class, headline = _aggregate_severity(rs)
    assert per_class["103"] == pytest.approx(0.7)
    assert headline == pytest.approx(0.7)


def test_aggregate_max_across_classes() -> None:
    rs = [_make_resp(s101=0.3, s103=0.8), _make_resp(s101=0.4, s103=0.8), _make_resp(s103=0.8)]
    per_class, headline = _aggregate_severity(rs)
    # 103 median = 0.8, 101 median = 0 (only 2 of 3 had it present, but
    # we drop the absent one; sorted [0.3, 0.4] -> median 0.35)
    assert per_class["103"] == pytest.approx(0.8)
    assert headline == pytest.approx(0.8)


# --- Mock pipeline run ----------------------------------------------------- #


class MockPAIR:
    def __init__(self) -> None:
        self.search_results = {
            "X Inc.": [{"applicationNumberText": "17/000,001"}],
        }
        self.documents = {
            "17/000,001": [
                {"documentCode": "CTNF", "downloadUrl": "https://example/oa.pdf"},
            ]
        }
        self._client = None  # _fetch_pdf will return None gracefully

    async def search_applications(self, **kw) -> dict:
        return {"results": self.search_results.get(kw.get("applicant_name", ""), [])}

    async def list_documents(self, application_number: str) -> dict:
        return {"documents": self.documents.get(application_number, [])}


class MockEnsemble:
    def __init__(self) -> None:
        self.calls: list[str] = []

    async def classify(self, text: str, *, schema: str = "4class") -> list[LLMResponse]:
        self.calls.append(text[:50])
        # Return three "vendors" agreeing on §103 severity 0.5
        return [_make_resp(s103=0.5), _make_resp(s103=0.55), _make_resp(s103=0.45)]


def _run(coro):
    return asyncio.run(coro)


def test_run_one_application_handles_pdf_fetch_failure() -> None:
    """When _fetch_pdf returns None (no http client), we still complete."""
    rec = _run(run_one_application(
        pair_client=MockPAIR(),
        ensemble=MockEnsemble(),
        application_number="17/000,001",
        ticker="X",
        matched_candidate="X Inc.",
    ))
    # 1 OA listed, but PDF download fails (no inner client) → 0 classified.
    assert rec.n_office_actions == 1
    assert rec.n_classified == 0
    assert rec.severity_max is None


def test_run_pipeline_writes_manifest(tmp_path, monkeypatch) -> None:
    from uspto_office_action_llm import manifest as M
    monkeypatch.setattr(M, "DATA_DIR", tmp_path)
    from uspto_office_action_llm import pipeline as P
    monkeypatch.setattr(P, "manifest_path", M.manifest_path)
    monkeypatch.setattr(P, "append_jsonl", M.append_jsonl)

    plan = FetchPlan(
        ticker="X", legal_name="X INC", candidate_assignees=["X Inc."],
        filing_date_from="2024-01-01", filing_date_to="2024-12-31",
    )
    out = _run(run_pipeline(pair_client=MockPAIR(), ensemble=MockEnsemble(), plans=[plan]))
    assert len(out) == 1
    # Manifest file got a row
    p = M.manifest_path("severity_classify", jsonl=True)
    assert p.exists()
    rows = list(M.read_jsonl(p))
    assert len(rows) == 1
    assert rows[0]["ticker"] == "X"
