"""Fetch driver tests with mocked PAIR client (no network)."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from uspto_office_action_llm.fetch_driver import (
    FetchPlan,
    fetch_application,
    run_firm,
    search_apps_for_firm,
    _is_office_action_doc,
)


class MockPAIR:
    """In-memory PAIRLike for tests."""

    def __init__(self, *, search_results: dict[str, list[dict]],
                 documents: dict[str, list[dict]]) -> None:
        self.search_results = search_results
        self.documents = documents
        self.search_calls: list[dict] = []
        self.list_calls: list[str] = []

    async def search_applications(
        self,
        *,
        applicant_name: str | None = None,
        filing_date_from: str | None = None,
        filing_date_to: str | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> dict:
        self.search_calls.append({"applicant": applicant_name, "offset": offset, "limit": limit})
        rows = self.search_results.get(applicant_name or "", [])
        return {"results": rows[offset : offset + limit]}

    async def list_documents(self, application_number: str) -> dict:
        self.list_calls.append(application_number)
        return {"documents": self.documents.get(application_number, [])}


def _run(coro):
    return asyncio.run(coro)


def test_is_office_action_doc_recognises_codes() -> None:
    assert _is_office_action_doc({"documentCode": "CTNF"})
    assert _is_office_action_doc({"documentCode": "CTFR"})
    assert _is_office_action_doc({"doc_code": "CTNFTR"})
    assert _is_office_action_doc({"documentCode": "ABST"}) is False
    assert _is_office_action_doc({}) is False


def test_search_apps_dedups_across_candidates() -> None:
    mock = MockPAIR(
        search_results={
            "Apple Inc.": [{"applicationNumberText": "17/123,456"}],
            "APPLE INC": [{"applicationNumberText": "17/123,456"},
                          {"applicationNumberText": "17/777,777"}],
        },
        documents={},
    )
    plan = FetchPlan(
        ticker="AAPL",
        legal_name="APPLE INC",
        candidate_assignees=["Apple Inc.", "APPLE INC"],
        filing_date_from="2024-01-01",
        filing_date_to="2024-12-31",
    )
    apps = _run(search_apps_for_firm(mock, plan))
    nums = [an for an, _ in apps]
    assert sorted(nums) == ["17/123,456", "17/777,777"]


def test_search_apps_pagination_stops_when_short() -> None:
    mock = MockPAIR(
        search_results={"X": [{"applicationNumberText": f"A{i}"} for i in range(50)]},
        documents={},
    )
    plan = FetchPlan(
        ticker="X", legal_name="X", candidate_assignees=["X"],
        filing_date_from="2024-01-01", filing_date_to="2024-12-31",
    )
    apps = _run(search_apps_for_firm(mock, plan, page_size=100))
    # 50 < page_size => one search call total per candidate
    assert len(apps) == 50
    assert len(mock.search_calls) == 1


def test_fetch_application_counts_office_actions() -> None:
    mock = MockPAIR(
        search_results={},
        documents={
            "17/000,001": [
                {"documentCode": "CTNF"},
                {"documentCode": "CTFR"},
                {"documentCode": "ABST"},  # not an OA
                {"doc_code": "CTNFTR"},
            ]
        },
    )
    res = _run(fetch_application(mock, "17/000,001", parse=False))
    assert res.n_documents == 4
    assert res.n_office_actions == 3
    assert res.error is None


def test_fetch_application_handles_list_documents_error() -> None:
    class Boom:
        async def list_documents(self, application_number: str) -> dict:
            raise RuntimeError("simulated 500")
        async def search_applications(self, **kw) -> dict:
            return {"results": []}
    res = _run(fetch_application(Boom(), "17/000,002", parse=False))
    assert res.error and "list_documents:RuntimeError" in res.error


def test_run_firm_writes_manifest_and_skips_seen(tmp_path, monkeypatch) -> None:
    # Redirect manifest into tmp_path
    from uspto_office_action_llm import manifest as M
    monkeypatch.setattr(M, "DATA_DIR", tmp_path)
    from uspto_office_action_llm import fetch_driver as FD
    monkeypatch.setattr(FD, "manifest_path", M.manifest_path)
    # also point fetch_driver's read_jsonl/append_jsonl to refreshed module
    monkeypatch.setattr(FD, "append_jsonl", M.append_jsonl)
    monkeypatch.setattr(FD, "read_jsonl", M.read_jsonl)

    mock = MockPAIR(
        search_results={"X Inc.": [{"applicationNumberText": "A1"},
                                    {"applicationNumberText": "A2"}]},
        documents={"A1": [{"documentCode": "CTNF"}],
                   "A2": [{"documentCode": "CTFR"}]},
    )
    plan = FetchPlan(
        ticker="X", legal_name="X INC", candidate_assignees=["X Inc."],
        filing_date_from="2024-01-01", filing_date_to="2024-12-31",
    )
    r1 = _run(run_firm(mock, plan, parse=False))
    assert {x.application_number for x in r1} == {"A1", "A2"}

    # Re-run: skip_seen=True should yield no new fetches
    r2 = _run(run_firm(mock, plan, parse=False, skip_seen=True))
    assert r2 == []
