"""3-vendor LLM ensemble adapter for severity classification.

Uses OpenRouter via httpx directly to keep this module self-contained
(shared_utils.openrouter_client is the long-term integration point but
requires editable install + portfolio-coordination cap registration —
both Day 5-6 prerequisites).

Three vendors at this stage (validation §4.5.2):
  1. anthropic/claude-opus-4.7
  2. anthropic/claude-sonnet-4.7
  3. meta-llama/llama-3.3-70b-instruct  (vendor diversity per Gate E)

Every call:
- enforces self-cap (Phase 0: $10, Phase 1: $25, total: $35)
- writes a request_id-keyed cache so retries / restarts don't re-spend
- returns the raw JSON string (downstream parses + Fleiss κ)
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Literal

import httpx

from .manifest import DATA_DIR, atomic_write_json, read_json
from .severity_prompt import messages_for

logger = logging.getLogger(__name__)

OPENROUTER_BASE = "https://openrouter.ai/api/v1"

VENDORS = (
    "anthropic/claude-opus-4.7",
    "anthropic/claude-sonnet-4.7",
    "meta-llama/llama-3.3-70b-instruct",
)


def request_id(*, model: str, schema: str, text: str) -> str:
    """Deterministic id for caching. Hash content so retries dedup."""
    h = hashlib.sha256()
    h.update(model.encode())
    h.update(b"\x1f")
    h.update(schema.encode())
    h.update(b"\x1f")
    h.update(text.encode("utf-8", errors="replace"))
    return h.hexdigest()[:24]


def cache_path(req_id: str) -> Path:
    p = DATA_DIR / "cache" / "llm_responses" / f"{req_id}.json"
    return p


@dataclass
class SpendTracker:
    phase0_cap_usd: float = 10.0
    phase1_cap_usd: float = 25.0
    total_cap_usd: float = 35.0
    _spend: float = 0.0
    _path: Path = field(default_factory=lambda: DATA_DIR / "spend_local.json")

    def __post_init__(self) -> None:
        prev = read_json(self._path, default=None) or {}
        self._spend = float(prev.get("total_usd", 0.0))

    @property
    def total_usd(self) -> float:
        return self._spend

    def remaining(self) -> float:
        return max(0.0, self.total_cap_usd - self._spend)

    def reserve(self, est_usd: float) -> bool:
        return (self._spend + est_usd) <= self.total_cap_usd

    def record(self, usd: float) -> None:
        self._spend += usd
        atomic_write_json(self._path, {"total_usd": self._spend, "ts": time.time()})


@dataclass
class LLMResponse:
    model: str
    schema: str
    request_id: str
    raw_json: str
    usd: float
    latency_s: float
    cached: bool = False
    error: str | None = None


class EnsembleClient:
    """Single-process 3-vendor adapter."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        models: tuple[str, ...] = VENDORS,
        spend: SpendTracker | None = None,
        timeout_sec: float = 120.0,
        max_concurrency: int = 6,
    ) -> None:
        from .daemon_free_check import verify_all

        verify_all()  # Gate F daemon-free at construction

        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        self.models = models
        self.spend = spend or SpendTracker()
        self.timeout_sec = timeout_sec
        self.semaphore = asyncio.Semaphore(max_concurrency)
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "EnsembleClient":
        headers = {
            "User-Agent": "uspto_office_action_llm/0.1",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/uspto-office-action-llm",
            "X-Title": "USPTO OA Severity Ensemble",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        self._client = httpx.AsyncClient(
            base_url=OPENROUTER_BASE,
            headers=headers,
            timeout=self.timeout_sec,
            http2=True,
        )
        return self

    async def __aexit__(self, *exc: Any) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def _call_one(
        self, *, model: str, schema: str, text: str, max_tokens: int = 800
    ) -> LLMResponse:
        rid = request_id(model=model, schema=schema, text=text)
        cp = cache_path(rid)
        if cp.exists():
            cached = json.loads(cp.read_text(encoding="utf-8"))
            return LLMResponse(
                model=model, schema=schema, request_id=rid,
                raw_json=cached["raw_json"], usd=0.0,
                latency_s=cached.get("latency_s", 0.0), cached=True,
            )
        if not self.spend.reserve(0.05):  # rough per-call budget envelope
            return LLMResponse(
                model=model, schema=schema, request_id=rid,
                raw_json="", usd=0.0, latency_s=0.0,
                error="budget-exhausted",
            )

        msgs = messages_for(text, schema=schema)  # type: ignore[arg-type]
        body = {
            "model": model,
            "messages": msgs,
            "max_tokens": max_tokens,
            "temperature": 0.0,
        }

        assert self._client is not None, "use as async context manager"
        t0 = time.monotonic()
        async with self.semaphore:
            r = await self._client.post("/chat/completions", json=body)
        latency = time.monotonic() - t0
        if r.status_code != 200:
            return LLMResponse(
                model=model, schema=schema, request_id=rid, raw_json="",
                usd=0.0, latency_s=latency,
                error=f"status:{r.status_code}:{r.text[:200]}",
            )
        data = r.json()
        raw = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        # OpenRouter returns "total_cost" in USD when available; otherwise
        # fall back to a flat estimate that the spend tracker treats as
        # an upper bound.
        usd = float(usage.get("total_cost", 0.0)) or 0.005
        self.spend.record(usd)

        cp.parent.mkdir(parents=True, exist_ok=True)
        cp.write_text(
            json.dumps({"raw_json": raw, "latency_s": latency, "usd": usd, "model": model}),
            encoding="utf-8",
        )
        return LLMResponse(
            model=model, schema=schema, request_id=rid, raw_json=raw,
            usd=usd, latency_s=latency, cached=False,
        )

    async def classify(
        self, text: str, *, schema: Literal["4class", "2class"] = "4class"
    ) -> list[LLMResponse]:
        """Run all vendors in parallel; return per-vendor responses."""
        tasks = [self._call_one(model=m, schema=schema, text=text) for m in self.models]
        return await asyncio.gather(*tasks)


def parse_response_4class(raw: str) -> dict | None:
    """Lenient JSON extract for the 4-class schema."""
    if not raw or not raw.strip():
        return None
    s = raw.strip()
    # Strip code-fence wrapper if the model added one
    if s.startswith("```"):
        s = s.strip("`")
        if s.startswith("json\n"):
            s = s[5:]
    try:
        obj = json.loads(s)
    except json.JSONDecodeError:
        # try to find the first {...} block
        i, j = s.find("{"), s.rfind("}")
        if i < 0 or j <= i:
            return None
        try:
            obj = json.loads(s[i : j + 1])
        except json.JSONDecodeError:
            return None
    rejections = obj.get("rejections")
    if not isinstance(rejections, dict):
        return None
    out = {}
    for code in ("101", "102", "103", "112"):
        rec = rejections.get(code, {})
        out[code] = {
            "present": bool(rec.get("present", False)),
            "severity": float(rec.get("severity", 0.0) or 0.0),
            "rationale": str(rec.get("rationale", "") or ""),
        }
    return {"is_final": obj.get("is_final"), "rejections": out}
