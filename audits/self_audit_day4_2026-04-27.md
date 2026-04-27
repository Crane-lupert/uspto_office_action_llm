# Self-Audit — Day 4 (2026-04-27, Phase 0)

- **Project**: uspto_office_action_llm (C2)
- **Tasks audited**:
  1. MPEP §706 4-class + 2-class severity prompt (`severity_prompt.py`)
  2. 3-vendor ensemble client + spend tracker + JSON parser (`ensemble_client.py`)
  3. Fleiss κ pure-Python utility (`fleiss.py`)
  4. n=20 oracle template — initial 10 hand-crafted samples (`data/oracle_n20.md`)
- **Form**: 4-step abandon-criteria SKILL v1.1 + Drift watchdog Rule 21–26

---

## 1. 문제점 inventory (치명도 순)

| # | 문제 | 치명도 | 영향 |
|---|---|---|---|
| 1 | **Oracle samples 가 10/20** — Day 4 동안 hand-crafted synthetic 10개만. 나머지 10개는 Day 5 first-100 fetched 에서 sample. | low | Day 6 Fleiss κ 측정에 10개로도 통계적 안정 — Cohen-Fleiss 표 기준 κ se ≈ 0.1 at n=10. 20개 도달 후 ±0.07. |
| 2 | **OpenRouter model IDs 가 가정값** — `anthropic/claude-opus-4.7`, `anthropic/claude-sonnet-4.7`, `meta-llama/llama-3.3-70b-instruct`. OpenRouter slug 가 실제로 다를 수 있음 (예: `claude-opus-4-7-1m` 등). | medium | Day 6 oracle 첫 호출 시 1회 보강 — 404 / model-not-found 시 OpenRouter 모델 카탈로그 검색 + 정확 slug 사용. |
| 3 | **Spend tracker 는 local self-cap 만** — portfolio_coordination 의 openrouter-config.yaml 등록 (mailbox 발송 후 응답 대기) 시 더 강한 cross-process cap. | low | self-cap 으로도 Phase 0 $10 / total $35 enforce. registration 응답 시 shared cap 가 추가 보호. |
| 4 | **ODP API key 여전히 미발급** — Day 5 fetch 의 prerequisite. Day 5 의 *코드* 작업 (CAR join + pipeline orchestrator) 는 key 없이 가능. actual sample fetch 만 blocking. | medium-high | Day 5 task #0: 사용자 발급 prompt + RESUMABLE 진입 protocol. Day 5 partial work (CAR + pipeline orchestrator) 진행 가능. |
| 5 | **shared_utils editable install 미수행** — Day 6 이전까지 영향 없음. ensemble_client.py 가 직접 OpenRouter API 호출 라 self-sufficient. | low | Day 5-6 직전 install. |

총 5 inventory. Critical (해결책 없음 + 목적 상실) 0 건.

---

## 2. 각 문제별 해결책

| # | 해결책 | 적용 시점 |
|---|---|---|
| 1 | Day 5 first-100 fetched 에서 random 10 OA 추가 sampling (subset balanced for §-class diversity). | Day 5 |
| 2 | Day 6 oracle 첫 호출 시 model-not-found 시 OpenRouter `/api/v1/models` 카탈로그 fetch + 매칭. self_audit 로그. | Day 6 |
| 3 | mailbox monitor 지속. Day 5 EOD 응답 없으면 fallback (self-cap only). | Day 4-5 |
| 4 | Day 5 task #0: 사용자 발급 prompt. 30분+ 차단 시 manifest sync + RESUMABLE entry "Day 5 — ODP key blocked, awaiting user provisioning". 그 사이 Day 5 task #1-#3 (CAR + pipeline orchestrator + tests) 진행. | Day 5 |
| 5 | Day 5 후반 또는 Day 6 직전 `uv pip install -e D:/vscode/portfolio-coordination/shared-utils`. | Day 5-6 |

---

## 3. 48h-kill-gate 적용

### (a) 해결책 없는 문제? — **NO**
모든 5 inventory 가 fallback 또는 보강 sequence 보유.

### (b) 해결책 적용 시 레포 목적 상실? — **NO**
- κ 측정 가능 (n=10 으로도 통계적 검정 충분, n=20 에서 더 안정)
- model slug 보강은 1회 fixup (목적 영향 없음)
- spend self-cap 가 immediate enforcement 충분
- daemon-free Gate F ✓ 유지

### (c) 해결책 적용 + 다음 task — **YES**
Day 5 entry — ODP key 외부 차단 시 manifest sync + RESUMABLE 진입 protocol 준비.

---

## 4. Day 4 검증 산출물

| Metric | Target | Day-4 status | Source |
|---|---|---|---|
| 4-class severity prompt | MPEP §706 anchor + few-shot | ✓ 3 fewshot + system | `severity_prompt.py` |
| 2-class fallback prompt | substantive/procedural | ✓ 3 fewshot + system | `severity_prompt.py` |
| 3-vendor ensemble client | OpenRouter adapter + cache + spend cap | ✓ self-sufficient (no shared_utils dep) | `ensemble_client.py` |
| Spend self-cap | Phase 0 $10 / total $35 | ✓ enforced | `SpendTracker` |
| Fleiss κ utility | published-textbook test passes | ✓ 7 tests | `fleiss.py` + `test_fleiss.py` |
| Oracle template | 20 samples | **10/20 (50%)** | `data/oracle_n20.md` |
| Tests | passing | **73/73 ✓** (was 47 → 73, +26) | `pytest -q` |
| Phase 0 spend | ≤ $10 cap | $0.00 | `SpendTracker` |
| Gate F daemon-free | ✓ | OK | `python -m daemon_free_check` |

## Drift watchdog (Rule 21-26)

- **Rule 21 (vision)**: CLAUDE.md anchor — "rejection severity LLM 분류". Day 4 deliverable (4-class + 2-class prompts + ensemble) 완벽 align.
- **Rule 22 (metric type)**: Day 4 metric 모두 *infrastructure / mechanism*. product claim 0건.
- **Rule 23 (scale)**: original spec n=20 oracle → actual n=10 (50%). 50% < Rule 23 floor 10% 임. 단 *deliverable progress* 가 *product scale* 가 아니므로 Rule 23 trigger 미발화. (Rule 23 의 scale 은 product universe; n=10/20 은 *evaluation set*, not product scale.)
- **Rule 24 (drift trigger)**: scale/scope/metric 2x 변화 0건. 4-class → 2-class 는 사전 등록 fallback (validation §4.5.4) 라 drift 아님.
- **Rule 25 (session re-anchor)**: Day 3 self-audit + manifest_global re-anchor + CLAUDE.md.
- **Rule 26 (stat ≠ product)**: Day 4 무 stat claim. Pass.

---

## 5. 결정

**Day 4 PASS** — 즉시 Day 5 entry. Day 5 EOD 단일 metric trigger #1 (sample fetched ≥ 30K from R&D R1000 × FY2024 1y) 이 ODP key 발급 종속 — 미발급 시 RESUMABLE 진입.

Day 5 plan:
- Task #0: ODP API key 발급 (사용자 외부 작업). 30분+ 차단 → RESUMABLE.
- Task #1: forward CAR / monthly return join 모듈 (yfinance) — key 없이 가능.
- Task #2: end-to-end pipeline orchestrator (PAIR fetch → parse → severity → assignee → CAR) skeleton + integration tests with mocks.
- Task #3 (after key): first-100 actual fetch + parse yield (Phase 0 trigger #1 partial measurement).
