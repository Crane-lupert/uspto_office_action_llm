# Self-Audit — Day 3 (2026-04-27, Phase 0)

- **Project**: uspto_office_action_llm (C2)
- **Tasks audited**:
  1. Office Action PDF parser (pdfplumber + pypdf fallback, §101/102/103/112 anchor)
  2. PAIR fetch driver (search → list_docs → download → parse) with manifest checkpointing
  3. Mock-mode integration tests for fetch driver (no network)
- **Form**: 4-step abandon-criteria SKILL v1.1 + Drift watchdog Rule 21–26

---

## 1. 문제점 inventory (치명도 순)

| # | 문제 | 치명도 | 영향 |
|---|---|---|---|
| 1 | **ODP API endpoint paths 가 *추정* 값** — `/patent/applications/{appNum}/file-wrapper`, `/documents`, `/search` 모두 ODP 통상 패턴 + GitHub Go client 참조에 기반. official spec 의 dynamic JS 페이지 fetch 실패 (Day 1 WebFetch). | medium | Day 4-5 first-fetch 시점에 1회 보강 (실제 response shape 따라 path/필드명 수정). 본 리스크는 validation doc 의 trigger #1 (sample 미달) 발화 channel 안에 자연 흡수. |
| 2 | **PDF parser 가 minimal-PDF smoke 만 통과** — 실제 USPTO OA PDF 의 layout (forms + signature + boilerplate) 에 대한 검증 미진행. `extract_detailed_action` 의 anchor regex 가 실 USPTO 양식 변형 (e.g., "Status of Claims" 와 같은 sub-heading) 에 안 잡힐 가능성. | medium | Day 4-5 first-100 fetch 시 anchor hit-rate 측정 + 1회 보강 (anchor 패턴 추가). validation doc trigger #2 (n=10 dry-run pass < 7/10) 가 mechanical 발화 channel. |
| 3 | **ODP API key 미발급** — Day 4 oracle pilot prep 에는 영향 없음 (synthetic OA text 사용 가능). Day 4 task #0 으로 격상 (사용자 발급 필요). 30분+ 차단 시 RESUMABLE. | medium-high | Day 4-5 fetch 실제 진행에는 prerequisite. fall-back: oracle pilot 를 SAMPLE_103 / SAMPLE_101_102 + 추가 hand-crafted text 6-8개로 구성 (기존 oa_parser tests 의 sample text 활용). |
| 4 | **OpenRouter cap registration pending** — Day 1 mailbox request 후 응답 미수신. SessionStart hook 에서 inbox 자동 체크되지만 Day 3 동안 응답 없음. | medium | Day 6 oracle inference 시작 전까지만 등록되면 OK. fallback: 직접 OpenRouter API + self-cap. |
| 5 | **shared_utils 패키지 editable install 미수행** — manifest.py 가 self-sufficient 라 Day 3 까지 영향 없음. Day 6 openrouter_client 사용 직전 install 필요. | low | Day 5-6 task. |
| 6 | **fetch_driver 의 _fetch_pdf 가 ODP 의 download URL 필드명 추정** — `downloadUrl` / `documentDownloadUrl` / `pdfUrl` 셋 중 하나로 가정. 실제 spec 미확인. | medium | Day 4-5 first-fetch 에서 1회 보강. |

총 6 inventory. Critical (해결책 없음 + 목적 상실) 0 건.

---

## 2. 각 문제별 해결책

| # | 해결책 | 적용 시점 |
|---|---|---|
| 1 | Day 4-5 first-fetch 시 PAIR API 응답 schema 캡처 → 필드 매핑 보강 1회. response 구조가 통상 ODP convention 과 크게 다르면 trigger #1 (sample 미달) 발화. | Day 4-5 |
| 2 | Day 4-5 first-100 OA PDF 에 대해 parse yield (anchor hit-rate, section detection rate) 측정 → 70% 미만 시 anchor 패턴 추가 / boilerplate skip 휴리스틱 보강 1회. | Day 4-5 |
| 3 | Day 4 task #0 으로 격상. 사용자 발급 필요 (data.uspto.gov/apis/getting-started, free, ~30 min). 미발급 시 oracle pilot 를 synthetic text 로 진행 (Day 4 부분 가능, Day 5-6 dry-run 만 blocking). | Day 4 |
| 4 | mailbox monitor 지속. Day 5 EOD 까지 미응답 시 fallback (직접 OpenRouter API + $35 self-cap enforce). | Day 4-5 |
| 5 | Day 5-6 직전 `uv pip install -e D:/vscode/portfolio-coordination/shared-utils`. | Day 5-6 |
| 6 | Day 4-5 first-fetch 에서 download URL 필드명 검증 + 1회 보강. | Day 4-5 |

---

## 3. 48h-kill-gate 적용

### (a) 해결책 없는 문제? — **NO**
모든 6 inventory 가 fallback path 또는 Phase 보강 sequence 보유.

### (b) 해결책 적용 시 레포 목적 상실? — **NO**
- daemon-free Gate F ✓ 유지 (SEC 호출 0)
- Cotropia 후속 financial-extension 미발견 (next weekly 2026-05-04)
- universe = 250 firm (Day 2 gate PASS)
- parser + fetch driver = Day 3 gate PASS (mock-mode integration ✓)

### (c) 해결책 적용 + 다음 task — **YES**
다음 task: Day 3 EOD 마무리 (checkpoint + commit) → Day 4 entry. Day 4 = MPEP §706 4-class severity prompt + n=20 oracle template + 3-vendor ensemble client setup.

---

## 4. Day 3 검증 산출물

| Metric | Target | Day-3 status | Source |
|---|---|---|---|
| OA PDF parser (text 추출 + section anchor) | 작성 + 단위 테스트 | ✓ 10 tests | `src/uspto_office_action_llm/oa_parser.py`, `tests/test_oa_parser.py` |
| Section detection (101/102/103/112) | 4 patterns | ✓ all 4 | `SECTION_PATTERNS` dict |
| Final/Non-Final flag | working | ✓ (NON_FINAL precedence fixed) | `extract_detailed_action` |
| PAIR fetch driver | 작성 + mock 통합 테스트 | ✓ 6 tests | `src/uspto_office_action_llm/fetch_driver.py`, `tests/test_fetch_driver.py` |
| Manifest resumability | seen-skip + atomic append | ✓ test passes | `_already_seen_apps` + `append_jsonl` |
| Tests | passing | **47/47 ✓** | `pytest -q` |
| Phase 0 spend | ≤ $10 cap | $0.00 | n/a |
| Gate F daemon-free | ✓ | OK | `python -m daemon_free_check` |

## Drift watchdog (Rule 21-26)

- **Rule 21 (vision)**: CLAUDE.md anchor — "USPTO PAIR API office action rejection text → LLM rejection severity → R&D-intensive cross-section equity alpha". Day 3 deliverable (PDF parse + fetch orchestrator) align with anchor.
- **Rule 22 (metric type)**: Day 3 metric all *infrastructure / mechanism* (parser hit-rate, mock test coverage). product claim 0건.
- **Rule 23 (scale)**: Day 3 데이터 fetch 0 (API key 미발급). expected — first-100 fetch 는 Day 4-5.
- **Rule 24 (drift trigger)**: scale/scope/metric 2x 변화 0건. (PDF parser 의 fallback chain pdfplumber→pypdf 추가는 validation doc §4.5.3 의 사전 등록.)
- **Rule 25 (session re-anchor)**: Day 2 self-audit + manifest_global re-anchor + CLAUDE.md.
- **Rule 26 (stat ≠ product)**: Day 3 무 stat claim. Pass.

---

## 5. 결정

**Day 3 PASS** — 즉시 Day 4 entry 자동 진행.

Day 4 plan:
- Task #0 (NEW): ODP API key 발급 prompt to user (RESUMABLE 진입 protocol if blocked > 30 min). Day 4 의 *코드* 작업은 key 없이 가능.
- Task #1: MPEP §706 4-class severity prompt (101/102/103/112 + 2-class fallback "substantive vs procedural") + system message + few-shot.
- Task #2: 3-vendor ensemble client (Opus 4.7 / Sonnet 4.7 / Llama-3.3-70B) — adapter over OpenRouter API. Cap $35 enforced.
- Task #3: n=20 oracle template + scoring rubric (Fleiss κ measurement Day 6).
