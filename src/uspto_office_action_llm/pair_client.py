"""USPTO Open Data Portal (ODP) Patent File Wrapper API client.

Skeleton (Day 1). Replaces legacy Beta Developer Hub PAIR API which
shuts down 2026-05-29. ODP is the live target.

- Base URL (ODP): https://api.uspto.gov/api/v1/
- Auth: X-API-KEY header (from env USPTO_ODP_API_KEY)
- Endpoints (planned):
    GET /patent/applications/{appNum}/file-wrapper
    GET /patent/applications/{appNum}/documents
    POST /patent/applications/search    (applicant + FY filter)
- Rate-limit policy: ODP default ~120 req/min/key (verify Day 2-3).
- daemon-free: SEC EDGAR domains blocked at .claude/settings.json layer.

The actual endpoint paths + query schema are validated by the Day 2-3
fetch dry-run; this module is the rate-limit + retry + manifest scaffold.
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import httpx
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

logger = logging.getLogger(__name__)

ODP_BASE_URL = "https://api.uspto.gov/api/v1"
USER_AGENT = "uspto_office_action_llm/0.1 (research; daemon-free)"

# Conservative rate limits. ODP per-key cap is documented as ~120 req/min;
# we run at ~60% of that to leave headroom for sibling repos sharing the
# same key (none planned today, but cheap to budget).
DEFAULT_RATE_LIMIT_PER_MIN = 72
DEFAULT_CONCURRENCY = 6
DEFAULT_TIMEOUT_SEC = 30.0

OFFICE_ACTION_DOC_CODES = (
    "CTNF",  # Non-Final Rejection
    "CTFR",  # Final Rejection
    "CTAV",  # Advisory Action
    "CTRS",  # Restriction Requirement
    "CTMS",  # Miscellaneous Action with SSP
    "CTNFTR",  # Non-Final w/ Track One
    "CTNF.",  # variants seen in dataset
)


class USPTOAPIError(RuntimeError):
    pass


class USPTORateLimited(USPTOAPIError):
    pass


@dataclass
class RateLimiter:
    """Simple token bucket. Per-process, shared across coroutines."""

    rate_per_min: int
    _tokens: float = 0.0
    _last_refill: float = 0.0

    def __post_init__(self) -> None:
        self._tokens = float(self.rate_per_min)
        self._last_refill = time.monotonic()

    async def acquire(self) -> None:
        while True:
            now = time.monotonic()
            elapsed = now - self._last_refill
            refill = elapsed * (self.rate_per_min / 60.0)
            if refill > 0:
                self._tokens = min(float(self.rate_per_min), self._tokens + refill)
                self._last_refill = now
            if self._tokens >= 1.0:
                self._tokens -= 1.0
                return
            sleep_s = (1.0 - self._tokens) / (self.rate_per_min / 60.0)
            await asyncio.sleep(max(sleep_s, 0.05))


class PAIRClient:
    """Async USPTO ODP client.

    Usage:
        async with PAIRClient() as c:
            meta = await c.get_application(appNum)
            docs = await c.list_documents(appNum)
            pdf = await c.fetch_document(doc_url)

    The client refuses to instantiate if the daemon-free Gate F check
    cannot find the required SEC denies in settings.json — fail loud.
    """

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str = ODP_BASE_URL,
        rate_limit_per_min: int = DEFAULT_RATE_LIMIT_PER_MIN,
        concurrency: int = DEFAULT_CONCURRENCY,
        timeout_sec: float = DEFAULT_TIMEOUT_SEC,
    ) -> None:
        from .daemon_free_check import verify_all

        verify_all()  # fail loud if Gate F not satisfied

        self.api_key = api_key or os.environ.get("USPTO_ODP_API_KEY")
        self.base_url = base_url.rstrip("/")
        self.rate_limiter = RateLimiter(rate_per_min=rate_limit_per_min)
        self.semaphore = asyncio.Semaphore(concurrency)
        self.timeout_sec = timeout_sec
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "PAIRClient":
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if self.api_key:
            headers["X-API-KEY"] = self.api_key
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers=headers,
            timeout=self.timeout_sec,
            http2=True,
        )
        return self

    async def __aexit__(self, *exc: Any) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def _get(self, path: str, **params: Any) -> dict:
        assert self._client is not None, "use as async context manager"
        await self.rate_limiter.acquire()
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(5),
            wait=wait_exponential_jitter(initial=1.0, max=30.0),
            retry=retry_if_exception_type((USPTORateLimited, httpx.TransportError)),
            reraise=True,
        ):
            with attempt:
                async with self.semaphore:
                    resp = await self._client.get(path, params=params or None)
                if resp.status_code == 429:
                    retry_after = float(resp.headers.get("Retry-After", "5"))
                    logger.warning("USPTO 429 on %s, sleeping %.1fs", path, retry_after)
                    await asyncio.sleep(retry_after)
                    raise USPTORateLimited(path)
                if resp.status_code >= 500:
                    raise USPTORateLimited(f"5xx on {path}: {resp.status_code}")
                if resp.status_code >= 400:
                    raise USPTOAPIError(f"{resp.status_code} on {path}: {resp.text[:300]}")
                return resp.json()
        raise USPTOAPIError(f"unreachable retry exit on {path}")

    async def get_application(self, application_number: str) -> dict:
        return await self._get(f"/patent/applications/{application_number}/file-wrapper")

    async def list_documents(self, application_number: str) -> dict:
        return await self._get(f"/patent/applications/{application_number}/documents")

    async def search_applications(
        self,
        *,
        applicant_name: str | None = None,
        filing_date_from: str | None = None,
        filing_date_to: str | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> dict:
        params: dict[str, Any] = {"offset": offset, "limit": limit}
        if applicant_name:
            params["applicantName"] = applicant_name
        if filing_date_from:
            params["filingDateFrom"] = filing_date_from
        if filing_date_to:
            params["filingDateTo"] = filing_date_to
        return await self._get("/patent/applications/search", **params)

    @staticmethod
    def is_office_action(doc_code: str) -> bool:
        if not doc_code:
            return False
        return doc_code.upper().startswith("CTNF") or doc_code.upper() in OFFICE_ACTION_DOC_CODES
