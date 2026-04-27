# ABANDONED — Project C2 (uspto_office_action_llm)

**Status**: KILLED 2026-04-27
**Reason**: Data-validity input-layer block — axis 3 (LLM severity on Office Action *text body*) input source moved behind ID.me wall (USPTO ODP migration, 2026-04). Anonymous-bulk-text access intersection no longer available.
**User decision**: ID.me verification path declined ("ID.me 못해먹겠는데"). Path 1 (PTOFFACT-only, underpowered LLM differentiation) judged insufficient for QR Scout HF-pod recruitment weapon thesis.
**Sunk cost**: 5 days simulated wall-clock, **$0.00 OpenRouter spend** (LLM call 0회), 87 tests passing, 9 modules.
**Postmortem**: [`d:/vscode/meta-harness/audits/2026-04-27-uspto-office-action-llm-killed-postmortem.md`](../meta-harness/audits/2026-04-27-uspto-office-action-llm-killed-postmortem.md)

---

## What worked (lift to next repo)

- ✓ PTOFFACT 663 MB anonymous bulk download via Playwright DOM-click trick (10.13 M rejection rows, §-class flags)
- ✓ Cotropia channel-direction discovery — *prior-art-as-value* (Cotropia) vs *applicant-receives-rejection* (C2), largely orthogonal (`analysis/cotropia_baseline_spec.md` §1.1)
- ✓ R&D-intensive R1000 universe (250 firms, top quartile R&D/Sales, IT 45% / Health Care 28% / sectors balanced)
- ✓ MPEP §706 4-class + 2-class fallback severity prompt (3 fewshot exemplars each, JSON-schema anchored)
- ✓ Pure-Python Fleiss κ + per-category one-vs-rest (validated against textbook)
- ✓ daemon-free Gate F (5 days, 0 SEC daemon calls; settings.json deny + runtime `verify_all()`)
- ✓ Phase 0 trigger #5 (Cotropia financial-extension scoop) — NOT FIRED (weekly check methodology archived)
- ✓ Y→C2 framework iteration: §4.5 input-layer contract from Y postmortem *worked* (C2 mechanical detect at Day 5 first-fetch attempt vs Y's 18h burst). Sunk cost reduction 86% ($3.25→$0).

## What didn't work (kill)

- ✗ USPTO ODP API → ID.me wall (Korean passport possible but 1-3일 verification + video interview, user declined)
- ✗ OA Weekly Zips API → migrated to ODP, ID.me-walled
- ✗ Patent Center anonymous → 2024-2025 사이 retrieval API 가 모두 405-gated
- ✗ S3 bulk bucket `developer-hub.s3.amazonaws.com/bdr-oa-bulkdata/` → 403 Access Denied
- ✗ Global Dossier per-application click → metadata anonymous OK, *PDF batch* 는 수만 click 비현실 (≈40-100h Playwright)
- ✗ Path 1 (PTOFFACT-only LLM batch ~500 OA via Playwright stealth) — axis 3 underpowered, HF QR weapon insufficient

## Reusable assets (87/87 tests passing)

| Module | Lift target |
|---|---|
| `src/uspto_office_action_llm/manifest.py` | All daemon-free + resumable batch repos |
| `src/uspto_office_action_llm/daemon_free_check.py` | Gate F repos (β2 / Z / disclosure_decay style) |
| `src/uspto_office_action_llm/resume.py` | All resumable batch repos |
| `src/uspto_office_action_llm/severity_prompt.py` | Future USPTO patent-text repo if ID.me path opens |
| `src/uspto_office_action_llm/ensemble_client.py` | All LLM-research repos (3-vendor + spend cap + cache) |
| `src/uspto_office_action_llm/fleiss.py` | All multi-rater repos |
| `src/uspto_office_action_llm/oa_parser.py` | Future OA-text repo |
| `src/uspto_office_action_llm/universe.py` + `build_universe.py` | All cross-section R&D-intensive repos |
| `src/uspto_office_action_llm/assignee.py` | All assignee→CIK→ticker mapping repos |
| `src/uspto_office_action_llm/car.py` | All cross-section equity repos |
| `src/uspto_office_action_llm/pipeline.py` | All LLM-text-mining alpha orchestrators |
| `src/uspto_office_action_llm/pair_client.py` | USPTO ODP client skeleton (post-ID.me retry candidate) |
| `analysis/cotropia_baseline_spec.md` | Cotropia frequency replication target spec |
| 5 daily self-audits | abandon-criteria SKILL refinement evidence |
| 5 daily checkpoints | daily-discipline template |

## Final commit chain

| Day | Commit | Deliverable |
|---|---|---|
| 1 | `0eb4bce` | Repo init + manifest + ODP client skeleton + Cotropia spec + Gate F |
| 2 | `04943a0` | R&D R1000 universe (250 firms) + assignee normalization (2333 candidates) |
| 3 | `37c0f8d` | OA PDF parser + PAIR fetch driver (mock-mode) |
| 4 | `5ae97f6` | MPEP severity prompts + 3-vendor ensemble + Fleiss κ + oracle 10/20 |
| 5 | `afaf7fb` | Forward-return CAR + end-to-end pipeline orchestrator |
| KILL | (this commit) | ABANDONED.md + CLAUDE.md KILLED header + manifest_global → KILLED |

## Reactivation criteria (if pursued in future)

C2 can be reactivated only if **all three** become true:
1. USPTO opens an *anonymous bulk* path to OA *text body* (not metadata) — e.g., USPTO reverses ID.me wall, or opens federated Login.gov, or releases new bulk dataset including text
2. Or user completes ID.me verification (Korean passport + 한국 utility bill + video interview, ~1-3 days)
3. Or scope changes to *Cotropia financial replication only* (axis 1+2+4) — but this is a separate repo / separate thesis (no LLM differentiation), should be a new project, not C2 reactivation

## See also

- `RESUMABLE.md` — last live snapshot (Day 5 EOD pre-kill)
- `audits/self_audit_day{1..5}_2026-04-27.md` — daily self-audit chain
- `analysis/scoop_check_2026-04-27.md` — Phase 0 trigger #5 weekly methodology
- `data/manifest_global.json` — final state (phase=KILLED)
- Postmortem (meta-harness): see top of this file
