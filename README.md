# Project C2 — USPTO Office Action Rejection LLM

USPTO PAIR API office action rejection text (특허 출원 거절 사유 자유 텍스트, 매년 ~80만 발행) LLM 으로 *rejection severity* 분류 (MPEP §706 기반) → R&D-intensive 회사의 future patent grant 확률 + stock price 영향 cross-section. **Methodology pod weapon**, **daemon-free** (Gate F ✓).

**Status**: Phase 0 (planned, 2026-04-27 launched).

## Key references

- **Cotropia 2025 (JELS) "Patents in Office Action Rejections"** — patent law scholarship (financial application 부재)
- McLean-Pontiff 2016 / Engelberg-McLean-Pontiff 2024 — factor decay reference
- Frazzini-Israel-Moskowitz — capacity model

## Differentiation

Cotropia 2025 의 *financial extension* — patent grant probability prediction → equity alpha cross-section. **Cotropia 흡수 risk**: incremental Sharpe ≥0.3 미달 시 → writeup-only freeze (negative incremental contribution 자체 publishable, paper 가치 보존).

## Realistic execution

patent prosecution 은 일반 trader 안 봄 → slow + 구조적 alpha. **monthly rebalancing OK, fast LLM 불필요**. alpha window 큼.

## Portfolio context

QR Scout buy-side weapon, methodology pod. Targets G-Research / Man AHL / Fidelity Systematic / Cubist methodology / Bridgewater systematic.

## Related (meta-harness)

- Reference validation: `d:/vscode/meta-harness/audits/2026-04-27-uspto-office-action-reference-validation.md`
- Phase 0 plan: `d:/vscode/meta-harness/audits/2026-04-27-project-uspto-office-action-phase0-plan.md`
- Overnight start prompt: `d:/vscode/meta-harness/audits/2026-04-27-project-uspto-office-action-overnight-start-prompt.md`
- Portfolio rules: `d:/vscode/meta-harness/docs/portfolio-research-rules.md`
