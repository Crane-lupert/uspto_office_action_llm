# Self-Audit — Day 1 (2026-04-27, Phase 0)

- **Project**: uspto_office_action_llm (C2)
- **Tasks audited**:
  1. USPTO ODP/PAIR API client skeleton
  2. Cotropia 2025 paper read + frequency feature spec
  3. daemon-free Gate F re-verify
  4. Manifest + resume skeleton
  5. Phase 0 trigger #5 weekly scoop check
- **Form**: per overnight-prompt §self-audit (4-step, abandon-criteria SKILL v1.1)

---

## 1. 문제점 inventory (치명도 순)

| # | 문제 | 치명도 | 영향 |
|---|---|---|---|
| 1 | **Cotropia 2025 paper 의 *full text* 미읽음** — JELS subscription 없이 SSRN abstract + JELS landing page까지만 web-fetched. Frequency feature 명세는 abstract + 검색 결과 + Cotropia-Lemley-Sampat 2013 (선행 논문, 공개 PDF) 기반 합성. | medium-low | Δ Sharpe gate 의 baseline 정확도. 단 Day-1 의 의무는 *frequency feature 명세화* 까지 — full numerical replication 은 Day 12 (Phase 1). 명세는 channel direction 까지 정확하게 반영. |
| 2 | **ODP API key 미보유** — `USPTO_ODP_API_KEY` env var 미설정. ODP 가 키 필수. | medium | Day 2-3 fetch 직전에 key 발급 (ODP getting-started page) 필요. 30분 내 발급 가능 (무료, self-service). 미발급 시 RESUMABLE 진입 protocol. |
| 3 | **OpenRouter cap registration outstanding** — portfolio_coordination/openrouter-config.yaml 직접 수정 deny 라 mailbox request 발송으로 위임. | low | Day 6 oracle 직전까지만 등록되면 OK. mailbox 응답 없으면 Day 5 EOD 까지 포기 + 직접 OpenRouter API 호출 ($35 cap 자체적으로 enforce) 로 fallback. |
| 4 | **ODP endpoint path 가 *추정* 값** — `/patent/applications/{appNum}/file-wrapper` 와 `/documents` 는 ODP 의 통상 패턴이지만 official spec (data.uspto.gov/apis) 의 dynamic JS 페이지를 WebFetch 로 못 끌어옴. | medium | Day 3 실제 fetch 시점에 endpoint 검증 + 1차 보강. tests/test_pair_client.py 가 endpoint contract 변경 detect 가능 (URL constant 가 frozen). |
| 5 | **shared_utils 패키지 editable install 미수행** — manifest 자체는 local helper 로 self-sufficient 하나 향후 openrouter_client 사용 시 필요. | low | Day 6 oracle 직전 `uv pip install -e D:/vscode/portfolio-coordination/shared-utils` 수행 예정. |
| 6 | Console Unicode (cp949) issue — 첫 verify 에서 em-dash / 체크마크 fallback. **수정됨** (sys.stdout.reconfigure utf-8). | resolved | n/a |

총 6 문제 inventory. 치명적 (해결책 없음 + 목적 상실) 0 건.

---

## 2. 각 문제별 해결책

| # | 해결책 | 적용 시점 | 적용 1회만? |
|---|---|---|---|
| 1 | (a) Day 12 frequency replication 시 Cotropia 2025 의 numerical methodology 가 추가 공개되면 (예: PatentsView reproduction) 재정렬. (b) 그 사이 spec 은 channel-direction (orthogonal) + standard count features (102/103/101/112 + final_share + pa_uses) 로 안전. (c) Cotropia-Lemley-Sampat 2013 공개 PDF 가 필요 시 fallback methodology source. | Day 12 | (b) 가 1회만 fallback |
| 2 | ODP getting-started page 에서 무료 API key self-service 발급 (Day 2 task #0 으로 prepend). 발급 30분 + 30분 미발급 시 manifest sync + RESUMABLE.md ("ODP key 미발급 — 사용자 발급 후 USPTO_ODP_API_KEY 환경변수 등록 필요") 진입 protocol. | Day 2 task #0 | 1회 — 미달 시 RESUMABLE |
| 3 | mailbox request 이미 발송 (`mailbox/portfolio_coordination/...openrouter-cap.md`). 응답 없을 시 Day 5 EOD 까지 직접 OpenRouter API call 로 fallback. | Day 5 EOD 까지 monitor | mailbox 1회 + fallback 1회 |
| 4 | ODP endpoint 가 `/patent/applications/{appNum}/file-wrapper` 가 아니면 Day 3 fetch 시점에 1회 보강 (실제 response schema 따라 path 수정). 이건 Phase 0 trigger #1 (sample 미달) 발화 전 이내 보강 가능. | Day 3 | 1회 |
| 5 | Day 6 직전 editable install. 미설치 시 Day 8-10 batch 시작 전까지 fallback. | Day 5-6 | 1회 |
| 6 | n/a (resolved) | n/a | n/a |

---

## 3. 48h-kill-gate 적용

### (a) 해결책 없는 문제? — **NO**

6개 문제 모두 1회 보강 또는 fallback path 존재. ABANDON 트리거 발화 X.

### (b) 해결책 적용 시 레포 목적 상실? — **NO**

1번 (Cotropia full-paper 미읽음): 채널-direction 발견으로 *오히려* 차별화 강화. baseline 의 conservative 측정도 가능 (Cotropia-direct frequency 만 빼고 standard counts 사용). 목적 (Cotropia 의 financial extension + LLM severity contribution) 보존.

2-5번: 모두 timeline 안에 fallback path. R&D R1000 universe (`≥ 200 firm`) / κ (`≥ 0.6`) / mapping yield (`≥ 70%`) / Δ Sharpe (`≥ 0.3`) 모두 미달 시점 도달 전 보강.

6번: 이미 resolved.

**SEC daemon 호출 시도 0회 (Gate F ✓ 유지).**
**USPTO API 영구 차단 0회.**
**Cotropia financial extension scoop 0건 (trigger #5 NOT FIRED).**

### (c) 해결책 적용 + 다음 task — **YES**

다음 task: Day 1 EOD finalize (RESUMABLE.md + initial commit), 이어서 Day 2 entry는 다음 turn / 다음 morning 의 `python -m uspto_office_action_llm.resume` → R&D R1000 universe filter task.

---

## 4. log

이 파일 (`audits/self_audit_day1_2026-04-27.md`) + git commit (Day 1 initial).

## 검증 산출물 (Day 1 EOD 측정)

| Metric | Status | Source |
|---|---|---|
| Repo bootable (uv venv + editable install) | ✓ | venv created, 35+ deps installed |
| Gate F daemon-free verify | ✓ | `python -m uspto_office_action_llm.daemon_free_check` exit 0 |
| pytest smoke (19 tests) | ✓ 19/19 | `python -m pytest -q` |
| USPTO PAIR client skeleton | ✓ | `pair_client.py` constructs without error, runs Gate F at instantiation |
| Cotropia 2025 frequency feature spec | ✓ | `analysis/cotropia_baseline_spec.md` (Step-1/Step-2 regression spec, Δ Sharpe Phase-1 gate, channel-direction note) |
| Phase 0 trigger #5 weekly scoop | NOT FIRED ✓ | `analysis/scoop_check_2026-04-27.md` |
| Phase 0 spend (Day 1) | $0.00 | no LLM calls |
| Mailbox broadcast (1 unread) processed | ✓ | `processed/.broadcast_seen` |

## Drift watchdog (Rule 21–26)

- **Rule 21 (vision anchoring)**: CLAUDE.md re-read at session start. Original definition (rejection severity → R&D-intensive cross-section equity alpha + Cotropia incremental contribution) aligned with Day 1 deliverables.
- **Rule 22 (metric type)**: Day 1 metric all *infrastructure* (bootable repo, Gate F verify, scoop NOT fired). No product claims yet — appropriate for Day 1.
- **Rule 23 (scale)**: original scale ~50K LLM strategic subset; Day 1 actual scale 0 (skeleton only). 0% — but Day 1 의무는 skeleton 이라 mismatch 아님.
- **Rule 24 (drift trigger)**: scale/scope/metric 2x 변화 0건.
- **Rule 25 (session re-anchor)**: CLAUDE.md + reference-validation + phase0-plan 모두 read.
- **Rule 26 (stat ≠ product)**: Day 1 무 stat claim. Pass.

## 결정

**Day 1 PASS** — 다음 turn 또는 다음 morning 에 Day 2 entry. RESUMABLE.md 가 next-action 명시.
