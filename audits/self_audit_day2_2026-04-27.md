# Self-Audit — Day 2 (2026-04-27, Phase 0)

- **Project**: uspto_office_action_llm (C2)
- **Tasks audited**:
  1. R&D-intensive R1000 universe filter (iShares IWB + yfinance)
  2. Top quartile filter logic (corrected)
  3. Assignee text normalization prep
- **Form**: 4-step abandon-criteria SKILL v1.1 + Drift watchdog Rule 21-26

---

## 1. 문제점 inventory (치명도 순)

| # | 문제 | 치명도 | 영향 |
|---|---|---|---|
| 1 | **Top quartile 정의 오류 (감지 + 수정 완료)** — 첫 구현이 *positive-R&D pool* 의 top 25% (82 firm) 를 계산. validation doc §4.5.1 의 의도는 *full R1000* 의 top 25% (~250 firm). 단일 commit 안에서 감지 + 1회 보강 적용 + Day 2 EOD gate PASS. | resolved | n/a |
| 2 | **Top 5 firms 의 extreme R&D/Sales ratio** — AUR 248, ROIV 18.9, DJT 11.6, ASTS 2.4, MRNA 1.6 등 pre-revenue / development-stage firm 의 ratio 가 분모 폭발로 outlier. | medium | Phase 1 rigor pass 에서 winsorize at 99th percentile or rank-based quintile portfolio 사용. Phase 0 blocker 아님 — universe count 자체는 250 으로 gate 통과. |
| 3 | **Subsidiary parent rollup 미구현** — assignee text candidates 가 *parent legal name* variants 에 한정. USPTO 의 실제 assignee 가 subsidiary brand (예: "Apple Computer", "Genentech" → Roche) 일 경우 mapping miss. | medium | Day 3 fetch 시점에 *fuzzy 매칭* + Day 4-5 sample 의 unmatched assignee 분석 후 1회 보강. validation doc 에서 "yield 80%" 가 보수적 목표로 사전 등록됨. |
| 4 | **yfinance R&D 데이터 coverage 33%** (1003 firms 중 329 positive R&D). Compustat 기준 (~50% coverage) 보다 낮음. | low | Top quartile (250) 가 채워지므로 영향 적음. R&D-intensive sector (Tech 45% / Health Care 28%) 분포가 sensible. |
| 5 | **ODP API key 미발급** — Day 3 actual fetch 직전 prerequisite. | high (blocking Day 3 actual fetch) | Day 3 work: PDF parser + fetch skeleton 은 key 없이 구축 가능. actual fetch 는 key 발급까지 RESUMABLE 진입 protocol. |
| 6 | **OpenRouter cap registration response 미수신** — mailbox request 발송 (Day 1) 후 response 없음. Day 6 oracle 시작 전까지만 등록되면 OK. | low | monitor (next session SessionStart hook 에서 check). Day 5 EOD 까지 미응답 시 fallback (직접 OpenRouter API + $35 self-cap). |

총 6 inventory. Critical (해결책 없음 + 목적 상실) 0 건. Resolved within-session 1건 (#1).

---

## 2. 각 문제별 해결책

| # | 해결책 | 적용 시점 |
|---|---|---|
| 1 | Resolved within session — `filter_top_quartile_rd` 가 full-universe denominator 사용 + `tests/test_universe.py` 5 unit tests 가 logic regression 방지. | Day 2 |
| 2 | Phase 1 rigor pass 에 winsorize@p99 + rank-based quintile sort. quintile portfolio 의 long-short return 측정에는 ratio absolute value 가 아닌 *rank* 만 필요해 outlier 영향 자연 완화. 사전 등록: `cotropia_baseline_spec.md` §2.5. | Phase 1 Day 11-13 |
| 3 | Day 3 first 100 fetch 시점에 unmatched assignee 식별 → manual subsidiary list 보강 (Apple Computer, Genentech, Beats Electronics, etc.). Day 4-5 oracle pilot 의 sample 에 subsidiary case 의도적 포함. validation doc trigger #2 (n=10 dry-run pass < 7/10) 가 mechanical 발화 channel. | Day 3-5 |
| 4 | yfinance source 가 결정적이면 OK. Phase 1 에서 더 정확한 Compustat 가 필요해지면 WRDS account 발급 가능 — 현재 Phase 0 budget 안에서 안 함. | Phase 1 only if needed |
| 5 | Day 3 task #0: ODP API key 발급 (data.uspto.gov/apis/getting-started, free, self-service, ~30 min). 30분+ 차단 → manifest sync + RESUMABLE entry "Day 3 — ODP key blocked". | Day 3 |
| 6 | mailbox monitor + Day 5 fallback path. | Day 5 EOD |

---

## 3. 48h-kill-gate 적용

### (a) 해결책 없는 문제? — **NO**

6개 문제 모두 fallback path 또는 Phase 보강 sequence 존재.

### (b) 해결책 적용 시 레포 목적 상실? — **NO**

- universe = 250 firm (gate PASS) — Compustat top quartile 와 동등 magnitude
- mapping yield 손실 risk 는 validation doc 에서 사전 가정 (80% target, 60% trigger 발화 floor) — 통상 yield 안에 들어갈 confidence
- Cotropia financial-extension scoop 0건 (trigger #5 NOT FIRED, 다음 weekly 2026-05-04)
- SEC daemon 호출 0회 / Gate F ✓
- USPTO API 차단 0회

### (c) 해결책 적용 + 다음 task — **YES**

다음 task: Day 2 EOD 마무리 (checkpoint + commit) 후 즉시 Day 3 entry. Day 3 = ODP API client live test (key 발급 후) + Office Action PDF parser 구축 + first-100 fetch.

---

## 4. Day 2 검증 산출물

| Metric | Target | Day-2 status | Source |
|---|---|---|---|
| R1000 ticker fetch | ≥ 800 | 1003 ✓ | `data/iwb_holdings_raw.csv` (165KB) |
| yfinance R&D coverage | n/a | 986/1003 ratio populated, 329 positive | `data/universe_r1000_raw.json` |
| **Universe ≥ 200 firm gate (Phase 0 #1 partial)** | ≥ 200 | **250 ✓** | `data/universe_r1000_rd.json` |
| Sector distribution | sensible | IT 45% / Health 28% / Comm 8% / Industrials 7% / Cons-Disc 6% / Fin 3% / others | top quartile breakdown |
| Cutoff R&D/Sales | reasonable | 4.6% (Baxter) | sorted ratios |
| Assignee candidates | ≥ avg 5/firm | 2333 / 250 = 9.3/firm ✓ | `data/assignee_candidates.json` |
| Phase 0 spend | ≤ $10 cap | $0.00 (no LLM calls) | n/a |
| Tests | passing | 31/31 ✓ | `pytest -q` |
| Gate F daemon-free | ✓ | OK | `python -m daemon_free_check` |

## Drift watchdog (Rule 21-26)

- **Rule 21 (vision)**: CLAUDE.md anchor — "USPTO PAIR API office action rejection text → LLM rejection severity → R&D-intensive cross-section equity alpha + future patent grant probability". Day 2 deliverable (universe = R&D-intensive R1000 top quartile) 정확 align.
- **Rule 22 (metric type)**: Day 2 metric 모두 *infrastructure / mechanism* (universe count, sector distribution, ratio coverage). product claim X.
- **Rule 23 (scale)**: validation doc spec ~250 firm. Actual 250 ✓. Ratio 100%.
- **Rule 24 (drift trigger)**: scale/scope/metric 2x 변화 0건. (Top quartile 정의 변경은 within-validation-doc clarification 이라 drift 아님 — 오히려 *원 정의 anchor 강화*.)
- **Rule 25 (session re-anchor)**: Day 1 RESUMABLE.md 재로드 + manifest_global.json + CLAUDE.md anchor.
- **Rule 26 (stat ≠ product)**: Day 2 무 stat claim. Pass.

---

## 5. 결정

**Day 2 PASS** — 즉시 Day 3 entry 자동 진행. 사용자 보고 불필요 (critical issue 없음, 자율 day cycle).

Day 3 plan:
- Task #0: ODP API key 발급 (외부 prerequisite, blocking actual fetch)
- Task #1: Office Action PDF parser (pdfplumber + pypdf2 fallback)
- Task #2: PAIR fetch driver skeleton + dry-run 1차 (key 발급 후 실제 fetch, 미발급 시 mock 으로 unit test 만)
- Task #3: first-100 office action fetched + parse yield 측정 (Phase 0 trigger #1 partial: yield ≥ 70% 자동 self-audit)
