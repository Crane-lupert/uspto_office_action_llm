"""PAIR fetch orchestrator.

Walks the R&D-intensive R1000 universe x assignee candidates, calls the
ODP search endpoint, lists documents per application, downloads and
parses office actions, and records progress to JSONL manifests.

Resumable: every batch boundary writes manifest atomically; restart
re-reads the manifest and skips already-completed application numbers.

The async client is injected so unit tests can mock it without httpx.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Awaitable, Callable, Iterable, Protocol

from .manifest import DATA_DIR, append_jsonl, manifest_path, read_jsonl
from .oa_parser import ParsedAction, parse_office_action

logger = logging.getLogger(__name__)


class PAIRLike(Protocol):
    """Subset of PAIRClient used by the driver — keeps tests light."""

    async def search_applications(
        self,
        *,
        applicant_name: str | None = ...,
        filing_date_from: str | None = ...,
        filing_date_to: str | None = ...,
        offset: int = ...,
        limit: int = ...,
    ) -> dict: ...

    async def list_documents(self, application_number: str) -> dict: ...


@dataclass
class FetchPlan:
    ticker: str
    legal_name: str
    candidate_assignees: list[str]
    filing_date_from: str
    filing_date_to: str


@dataclass
class FetchResult:
    application_number: str
    matched_candidate: str | None
    n_documents: int
    n_office_actions: int
    parsed_actions: list[ParsedAction] = field(default_factory=list)
    error: str | None = None


def _already_seen_apps() -> set[str]:
    """Return application numbers already recorded in pair_fetch manifest."""
    p = manifest_path("pair_fetch", jsonl=True)
    if not p.exists():
        return set()
    out: set[str] = set()
    for rec in read_jsonl(p):
        an = rec.get("application_number")
        if an:
            out.add(an)
    return out


def _is_office_action_doc(doc: dict) -> bool:
    code = (doc.get("documentCode") or doc.get("doc_code") or "").upper()
    if not code:
        return False
    return code.startswith("CTNF") or code in {
        "CTFR", "CTAV", "CTRS", "CTMS",
    }


async def _fetch_pdf(client: Any, doc: dict) -> bytes | None:
    """Best-effort PDF fetch.

    The ODP documents endpoint returns either a `downloadUrl` /
    `documentDownloadUrl` per item or a separate `/download/{id}` route.
    We try the `downloadUrl` field first; integration tests mock this.
    """
    url = (
        doc.get("downloadUrl")
        or doc.get("documentDownloadUrl")
        or doc.get("pdfUrl")
    )
    if not url:
        return None
    inner = getattr(client, "_client", None)
    if inner is None:
        return None
    r = await inner.get(url)
    if r.status_code != 200:
        return None
    return r.content


async def fetch_application(
    client: PAIRLike,
    application_number: str,
    *,
    matched_candidate: str | None = None,
    parse: bool = True,
) -> FetchResult:
    res = FetchResult(
        application_number=application_number,
        matched_candidate=matched_candidate,
        n_documents=0,
        n_office_actions=0,
    )
    try:
        listing = await client.list_documents(application_number)
    except Exception as e:
        res.error = f"list_documents:{type(e).__name__}:{str(e)[:120]}"
        return res

    docs = listing.get("documents") or listing.get("results") or []
    res.n_documents = len(docs)
    oa_docs = [d for d in docs if _is_office_action_doc(d)]
    res.n_office_actions = len(oa_docs)

    if not parse:
        return res

    for d in oa_docs:
        pdf = await _fetch_pdf(client, d)
        if not pdf:
            continue
        try:
            parsed = parse_office_action(pdf)
            res.parsed_actions.append(parsed)
        except Exception as e:
            logger.warning(
                "parse failed for %s doc %s: %s",
                application_number,
                d.get("documentIdentifier") or d.get("doc_id") or "?",
                e,
            )
    return res


async def search_apps_for_firm(
    client: PAIRLike,
    plan: FetchPlan,
    *,
    max_pages: int = 5,
    page_size: int = 100,
) -> list[tuple[str, str]]:
    """Return list of (application_number, matched_candidate)."""
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for cand in plan.candidate_assignees:
        for page in range(max_pages):
            try:
                resp = await client.search_applications(
                    applicant_name=cand,
                    filing_date_from=plan.filing_date_from,
                    filing_date_to=plan.filing_date_to,
                    offset=page * page_size,
                    limit=page_size,
                )
            except Exception as e:
                logger.warning(
                    "search failed for %s candidate=%r page=%d: %s",
                    plan.ticker, cand, page, e,
                )
                break
            results = resp.get("results") or resp.get("applications") or []
            if not results:
                break
            for r in results:
                an = (
                    r.get("applicationNumberText")
                    or r.get("applicationNumber")
                    or r.get("application_number")
                )
                if an and an not in seen:
                    seen.add(an)
                    out.append((an, cand))
            if len(results) < page_size:
                break  # last page
    return out


async def run_firm(
    client: PAIRLike,
    plan: FetchPlan,
    *,
    parse: bool = True,
    skip_seen: bool = True,
) -> list[FetchResult]:
    """End-to-end: search applications, then fetch + parse each."""
    apps = await search_apps_for_firm(client, plan)
    seen = _already_seen_apps() if skip_seen else set()

    results: list[FetchResult] = []
    for an, cand in apps:
        if an in seen:
            continue
        result = await fetch_application(client, an, matched_candidate=cand, parse=parse)
        # Persist progress per application — manifest is the resume point.
        append_jsonl(
            manifest_path("pair_fetch", jsonl=True),
            {
                "application_number": result.application_number,
                "matched_candidate": result.matched_candidate,
                "n_documents": result.n_documents,
                "n_office_actions": result.n_office_actions,
                "n_parsed": len(result.parsed_actions),
                "error": result.error,
                "ticker": plan.ticker,
                "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            },
        )
        results.append(result)
    return results
