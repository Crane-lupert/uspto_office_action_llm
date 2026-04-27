"""End-to-end pipeline orchestrator.

For each (firm, application, office-action) triple:

  1. PAIR search + list_documents + download PDF        (fetch_driver)
  2. PDF -> ParsedAction                                 (oa_parser)
  3. ParsedAction.detailed_text -> 3-vendor severity     (ensemble_client)
  4. (ticker, mailing_date) -> forward returns           (car)

The orchestrator is async + resumable. It does NOT run live by
default; clients are passed in so tests can mock them.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Awaitable, Callable, Iterable, Protocol

from .car import CAREvent, PriceLoader, compute_forward_returns
from .ensemble_client import LLMResponse, parse_response_4class
from .fetch_driver import FetchPlan, FetchResult, run_firm
from .manifest import append_jsonl, manifest_path

logger = logging.getLogger(__name__)


class PAIRLikeProto(Protocol):
    async def search_applications(self, **kw) -> dict: ...
    async def list_documents(self, application_number: str) -> dict: ...


class EnsembleProto(Protocol):
    async def classify(self, text: str, *, schema: str = "4class") -> list[LLMResponse]: ...


@dataclass
class PipelineRecord:
    ticker: str
    application_number: str
    n_office_actions: int
    n_classified: int
    severity_max: float | None = None  # max across §101/102/103/112 across vendors
    severity_per_class: dict[str, float] = field(default_factory=dict)
    forward_returns: dict[str, float | None] = field(default_factory=dict)
    error: str | None = None


def _aggregate_severity(responses: list[LLMResponse]) -> tuple[dict[str, float], float | None]:
    """Median-across-vendors per §-class severity; max across §-classes.

    Median is robust to one rogue vendor. The max-across-classes is the
    headline severity used for cross-section quintile portfolio sort.
    """
    parsed: list[dict] = []
    for r in responses:
        if r.error or not r.raw_json:
            continue
        p = parse_response_4class(r.raw_json)
        if p:
            parsed.append(p)

    if not parsed:
        return {}, None

    per_class: dict[str, float] = {}
    for code in ("101", "102", "103", "112"):
        vals = [
            float(p["rejections"][code]["severity"])
            for p in parsed
            if p["rejections"][code]["present"]
        ]
        if vals:
            vals.sort()
            mid = len(vals) // 2
            per_class[code] = (
                vals[mid] if len(vals) % 2 else (vals[mid - 1] + vals[mid]) / 2.0
            )
        else:
            per_class[code] = 0.0

    headline = max(per_class.values()) if per_class else None
    return per_class, headline


async def run_one_application(
    *,
    pair_client: PAIRLikeProto,
    ensemble: EnsembleProto,
    application_number: str,
    ticker: str,
    matched_candidate: str | None,
    schema: str = "4class",
) -> PipelineRecord:
    rec = PipelineRecord(
        ticker=ticker,
        application_number=application_number,
        n_office_actions=0,
        n_classified=0,
    )

    from .fetch_driver import fetch_application

    fetched = await fetch_application(
        pair_client, application_number,
        matched_candidate=matched_candidate, parse=True,
    )
    rec.n_office_actions = fetched.n_office_actions
    if fetched.error:
        rec.error = fetched.error
        return rec

    classified: list[LLMResponse] = []
    for parsed in fetched.parsed_actions:
        if not parsed.detailed_text:
            continue
        try:
            responses = await ensemble.classify(parsed.detailed_text, schema=schema)
        except Exception as e:
            logger.warning("ensemble classify failed for %s: %s", application_number, e)
            continue
        classified.extend(responses)
        rec.n_classified += 1

    per_class, headline = _aggregate_severity(classified)
    rec.severity_per_class = per_class
    rec.severity_max = headline
    return rec


async def run_pipeline(
    *,
    pair_client: PAIRLikeProto,
    ensemble: EnsembleProto,
    plans: Iterable[FetchPlan],
    schema: str = "4class",
) -> list[PipelineRecord]:
    """Walk every firm × applicant search hit; classify + checkpoint."""
    out: list[PipelineRecord] = []
    for plan in plans:
        # Discover applications
        from .fetch_driver import search_apps_for_firm

        apps = await search_apps_for_firm(pair_client, plan)
        for an, cand in apps:
            rec = await run_one_application(
                pair_client=pair_client,
                ensemble=ensemble,
                application_number=an,
                ticker=plan.ticker,
                matched_candidate=cand,
                schema=schema,
            )
            append_jsonl(
                manifest_path("severity_classify", jsonl=True),
                asdict(rec),
            )
            out.append(rec)
    return out
