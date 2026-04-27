# Project C2 — USPTO Office Action Rejection LLM

> **🛑 KILLED 2026-04-27** — data-validity input-layer block (axis 3 OA *text body* ID.me-walled by USPTO ODP migration; user declined ID.me path). See [`ABANDONED.md`](ABANDONED.md) and postmortem at `d:/vscode/meta-harness/audits/2026-04-27-uspto-office-action-llm-killed-postmortem.md`.
> Reusable assets: 9 src modules + 87/87 tests + Cotropia channel-direction spec. lift to next repo.
> Final commit chain: `0eb4bce` (Day 1) → `04943a0` → `37c0f8d` → `5ae97f6` → `afaf7fb` (Day 5) → kill commit.
> Reactivation requires: ID.me verification, OR a new anonymous bulk OA-text path, OR scope change to Cotropia-replication-only (separate repo).

---

> USPTO office action rejection text (특허 출원에 대한 거절 사유 자유 텍스트, 매년 ~80만 발행) LLM 으로 *rejection severity* 분류 → R&D-intensive 회사의 future patent grant 확률 + stock price 영향. Cotropia 2025 (JELS) 의 *financial extension*. Y-replacement portfolio 의 **methodology pod** weapon, launched 2026-04-27. **daemon-free** (Gate F ✓).
>
> Reference validation: `d:/vscode/meta-harness/audits/2026-04-27-uspto-office-action-reference-validation.md`. Phase 0 plan: `d:/vscode/meta-harness/audits/2026-04-27-project-uspto-office-action-phase0-plan.md`. Overnight prompt: `d:/vscode/meta-harness/audits/2026-04-27-project-uspto-office-action-overnight-start-prompt.md`.

---

## Purpose

USPTO PAIR API 의 office action rejection text → LLM *rejection severity* 분류 (MPEP §706 기반 4-class: §102 prior-art / §103 obviousness / §112 indefiniteness / §101 subject-matter, 또는 2-class fallback) → applicant firm 별 *future patent grant 확률* + stock price 영향 측정. **rejection severity high = patent moat 약화 = future monopoly 위협 = stock 압박**.

**핵심 가설**: R&D-intensive cross-section 안에서 office action rejection severity high quintile firm 의 forward 6m-12m CAR 가 low quintile 대비 underperform. patent prosecution 은 일반 trader 안 봄 → alpha window 큼 (slow + 구조적).

**기여**: Cotropia 2025 (JELS) "Patents in Office Action Rejections" 의 *financial application* 부재 (patent law 측면 한정). LLM severity score × cross-section equity alpha = incremental contribution. **Cotropia 흡수 risk**: incremental Sharpe ≥ 0.3 미달 시 → writeup-only freeze (negative incremental contribution 자체 publishable).

---

## Dependencies (공유 인프라)

- USPTO PAIR API 무료 (2010-2026, ~80만/y office action × 16y = ~12.8M sample, strategic subset 사용)
- applicant firm CIK → ticker mapping (Patent Public Search 또는 LexML 무료 일부)
- R&D-intensive firm universe (Compustat XRD/AT 또는 yfinance R&D 비율 추정)
- biotech / IT / hardware sector ETF (XBI / XLK / XLV) 베타 hedge
- OpenRouter: `shared_utils.openrouter_client.OpenRouterClient(project="uspto_office_action")`, project cap=$15
- Atomic IO: `shared_utils.atomic_io.atomic_write_json + FileLock`
- **SEC daemon 사용 X** (Gate F ✓)
- 체크포인트: 매일 `portfolio-coordination/checkpoints/<date>/uspto-office-action.md`
- Mailbox: `D:/vscode/portfolio-coordination/mailbox/uspto_office_action_llm/`

---

## Phase Scope

### Phase 0 — Week 1 (Day 1-7): PAIR API skeleton + sample fetch + dry-run + κ
- Day 1: repo init + manifest skeleton + USPTO PAIR API skeleton + Cotropia 2025 후속 paper 사전 조사 + Gate F 재확인
- Day 2-3: small sample fetch (R&D-intensive R1000 firms × 1y = ~30K-50K office actions, parent-application rollup mapping 적용)
- Day 4: 3-vendor LLM ensemble n=20 oracle pilot (MPEP §706 기반 객관 schema)
- Day 5: Fleiss κ ≥0.6 verify (4-class 또는 2-class fallback)
- Day 6: n=10 full-pipeline dry-run (PAIR text → LLM severity → applicant CIK match → forward CAR)
- **Day 7 EOD 단일 kill gate (5 AND)**: sample ≥30K + dry-run ≥7/10 + κ ≥0.6 + spend ≤$10 + Cotropia financial extension 후속 paper 미발견

### Phase 1 — Week 2-3 (Day 8-21): full sample + cross-section monthly + Cotropia incremental verify
- Day 8-12: full sample LLM inference (strategic subset 200K-500K office actions, 비용 cap 안에서)
- Day 13-15: cross-section R&D-intensive monthly portfolio + forward CAR 측정
- Day 16-17: **Cotropia 흡수 risk verify** — Cotropia 의 patent grant probability prediction 위에 *financial alpha 의 incremental Sharpe ≥0.3* 측정
- Day 18: rigor pass (FDR, DSR, bootstrap, contamination audit)
- Day 19-20: Streamlit dashboard + writeup
- Day 21: hard cap

---

## Day-by-Day Gate (요약)

- Day 1 EOD: PAIR skeleton + Cotropia 사전 조사
- Day 5 EOD: sample ≥30K + dry-run ≥5/10 + κ initial
- **Day 7 EOD: 단일 kill gate 5 AND**
- Day 14 EOD: cross-section spread Sharpe initial measure
- **Day 17 EOD: Cotropia incremental Sharpe ≥0.3 verify** (Phase 1 trigger #2)
- Day 21 EOD: hard cap

---

## Abandon Criteria (4-category, Phase 별 ≥3)

상세: reference-validation §4.

### Phase 0
1. **[Data-validity]** Day 5 EOD sample fetch < 30K → fetch retry / parent rollup expand 1회만, 미달 시 중단
2. **[Mechanism]** Day 6 n=20 pilot Fleiss κ < 0.6 → 4-class → 2-class 단순화 1회만, 재미달 시 중단
3. **[Resource]** Phase 0 spend > $10 → Phase 1 진입 보류
4. **[Product-market]** **Cotropia 2025 financial extension 후속 paper 출현** → 즉시 중단 (Cotropia 자체는 이미 인지)
5. **[Data-validity]** applicant CIK → ticker mapping coverage < 70% → mapping retry / R&D subset 축소 1회만

### Phase 1
1. **[Mechanism]** Day 14 cross-section spread Sharpe < 0.3 → negative writeup
2. **[Mechanism]** **Day 17 Cotropia incremental Sharpe < 0.3** → writeup-only freeze (full kill 아님, negative incremental contribution 자체 publishable)
3. **[Mechanism]** Day 18 FDR-adjusted alpha |t| < 2.0 → freeze
4. **[Resource]** Day 21 EOD hard cap
5. **[Data-validity]** Final analyzable sample < 100K → power 부족, writeup-only

---

## Realistic Execution Audit (C2 특수)

**핵심 차별**: patent prosecution 은 일반 trader 안 봄 — slow + 구조적 alpha. monthly rebalancing OK, fast LLM 불필요. 단 *Cotropia 학술 영역 vs production-level alpha distinction* 명시.

- Cotropia 2025: patent grant probability prediction (legal scholarship)
- C2 v1: equity alpha cross-section (financial application)
- incremental Sharpe ≥0.3 면 production claim, 미달이면 academic note (Cotropia 흡수 인정 + financial extension 의 한계)

---

## Inter-Repo Mailbox

QR Scout 멤버 간 파일 메시지 버스. 가입 사유: shared-utils + buy-side weapon.

- Inbox: `D:/vscode/portfolio-coordination/mailbox/uspto_office_action_llm/`
- 절차: `D:/vscode/portfolio-coordination/mailbox/SCHEMA.md`

처리: 응답 도입부 "📬 처리: N건" (0건 생략). **금지**: secret / .env / API key.

---

## 통계 Rigor Checklist

- [ ] IS/OOS: 2010-2020 IS, 2021-2026 OOS (frozen)
- [ ] FDR (severity class × horizon × sector = ~12 검정)
- [ ] Deflated Sharpe Ratio
- [ ] Bootstrap CI B=1000, cluster by month
- [ ] Newey-West 표준오차
- [ ] FF5+momentum 직교화
- [ ] **Cotropia incremental Sharpe ≥0.3** verify (Phase 1 의무)
- [ ] Contamination audit (LLM cutoff vs office action date + firm-name masking)

---

## Skill Harness

- `.claude/skills/abandon-criteria/SKILL.md` v1.1
- `.claude/skills/drift-watchdog/SKILL.md`
- `.claude/skills/karpathy-guidelines/SKILL.md`
- `.claude/skills/repo-autonomy-overnight/SKILL.md`

---

## Deliverables

**공통**:
- [ ] GitHub public repo + README
- [ ] Streamlit dashboard URL
- [ ] Paper draft 8-12p (SSRN, Cotropia 2025 financial extension positioning)
- [ ] Interview demo 5분 + CV/LinkedIn 1-line

**close 경로별** (`d:/vscode/meta-harness/reports/`):
- Success → `{{YYYY-MM-DD}}-uspto-office-action-paper-practical.md`
- Mechanical kill → `{{YYYY-MM-DD}}-uspto-office-action-postmortem.md`
- Cotropia 흡수 (incremental Sharpe < 0.3) → `{{YYYY-MM-DD}}-uspto-office-action-incremental-negative.md` (writeup-only, paper publishable)

---

## 핵심 차별화

- vs F1 (FDA AdComm): event-driven biotech vs cross-section R&D-intensive (overlap 가능 — pharma 가 patent 도 많음, mailbox 통한 orthogonality test)
- vs β2 (8-K Item 4.02): event-driven 각 vs cross-section monthly. SEC vs USPTO source 다름.
- vs Z (CAM Drift, closed): cross-section drift signal 단 SEC vs USPTO 다른 daemon
- vs disclosure_decay (meta-tool): C2 = direct alpha, advisor 는 disclosure_decay
