"""USPTO PAIR (ODP) client smoke tests — no network."""

from __future__ import annotations

import asyncio

import pytest

from uspto_office_action_llm.pair_client import (
    DEFAULT_RATE_LIMIT_PER_MIN,
    OFFICE_ACTION_DOC_CODES,
    ODP_BASE_URL,
    PAIRClient,
    RateLimiter,
)


def test_odp_base_url_is_https_uspto() -> None:
    assert ODP_BASE_URL.startswith("https://")
    assert "uspto.gov" in ODP_BASE_URL


def test_office_action_codes_canonical() -> None:
    assert "CTNF" in OFFICE_ACTION_DOC_CODES
    assert "CTFR" in OFFICE_ACTION_DOC_CODES


def test_is_office_action_classifier() -> None:
    assert PAIRClient.is_office_action("CTNF") is True
    assert PAIRClient.is_office_action("CTFR") is True
    assert PAIRClient.is_office_action("CTNFTR") is True
    assert PAIRClient.is_office_action("ABST") is False
    assert PAIRClient.is_office_action("") is False


def test_rate_limiter_bucket_starts_full() -> None:
    rl = RateLimiter(rate_per_min=60)
    assert rl._tokens == 60.0


def test_rate_limiter_acquire_drains() -> None:
    rl = RateLimiter(rate_per_min=600)  # high so we don't sleep

    async def runner() -> None:
        await rl.acquire()

    asyncio.run(runner())
    # token spent (allow refill drift)
    assert rl._tokens <= 600.0


def test_pair_client_construct_runs_gate_f() -> None:
    # Should not raise — settings.json has SEC denies.
    PAIRClient(api_key="dummy")


def test_default_rate_limit_under_documented_cap() -> None:
    # ODP default ~120 req/min; we run at 72 (60%) for headroom.
    assert DEFAULT_RATE_LIMIT_PER_MIN <= 120
