"""Gate F (daemon-free) regression tests.

These tests assert the project's daemon-free contract holds. They MUST
fail loud if anyone ever adds SEC EDGAR coupling, regardless of whether
the user intended it.
"""

from __future__ import annotations

import pytest

from uspto_office_action_llm.daemon_free_check import (
    GateFViolation,
    REQUIRED_SEC_DENIES,
    assert_no_sec_imports,
    assert_settings_deny,
    verify_all,
)


def test_settings_deny_has_sec_blocks() -> None:
    assert_settings_deny()


def test_required_sec_denies_constant() -> None:
    assert REQUIRED_SEC_DENIES == {
        "WebFetch(domain:data.sec.gov)",
        "WebFetch(domain:efts.sec.gov)",
        "WebFetch(domain:www.sec.gov)",
    }


def test_no_sec_imports() -> None:
    assert_no_sec_imports()


def test_verify_all_runs() -> None:
    verify_all()  # would raise if Gate F fails


def test_gate_f_violation_is_runtimeerror() -> None:
    assert issubclass(GateFViolation, RuntimeError)
