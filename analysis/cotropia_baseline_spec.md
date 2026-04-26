# Cotropia 2025 Frequency Baseline Spec — for Phase 1 Δ Sharpe Gate

- **Authors**: Christopher A. Cotropia, David L. Schwartz
- **Title**: "Patents Used in Patent Office Rejections as Indicators of Value"
- **Venue**: Journal of Empirical Legal Studies (JELS), 2025 (DOI: 10.1111/jels.12404)
- **SSRN**: [3274995](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3274995)
- **Spec written**: 2026-04-27 (Day 1 Phase 0)
- **Purpose**: Establish the *frequency-only baseline* against which C2's LLM-severity-augmented model must demonstrate **Δ Sharpe ≥ 0.3** at Day 17 (Phase 1 trigger #2). Negative-result framing also publishable — see §4.

---

## 1. Cotropia-Schwartz channel summary

The paper measures patent **value of the cited prior-art patent** by counting how often that patent is *used by a USPTO examiner* to reject another pending application under §102 (anticipation / novelty) or §103 (obviousness). The novelty:

> Conventional citation metrics (forward citations, examiner citations) ≠ rejection-causing references. Cotropia-Schwartz argue rejection-as-prior-art is more tightly tied to private value because the examiner has substantive reason to deem the cited patent invalidating.

**Key finding** (per JELS abstract + SSRN): rejection counts are *independently positively correlated* with patent renewal, litigation assertion, and claim count, **above and beyond forward / examiner citations**.

### 1.1 Channel direction (CRITICAL distinction vs C2)

| Dimension | Cotropia-Schwartz 2025 | C2 (this project) |
|---|---|---|
| Subject of measurement | The **prior-art patent** (the *cited* reference) | The **applicant's pending application** (the *receiver* of rejection) |
| Outcome variable | Patent value (renewal, litigation, claims) | Equity alpha (cross-section monthly portfolio CAR), forward grant probability |
| Feature | Count of times patent X is cited in 102/103 rejection of *other* applications | LLM severity classification of rejections received by firm F's applications (101/102/103/112) |
| Time alignment | Static, patent-level | Monthly cross-section, 12-month forward CAR |
| Universe | All US patents | R&D-intensive R1000 (top quartile XRD/SALES) |

**Implication**: The two channels are **largely orthogonal** — Cotropia measures *outgoing prior-art weight* of granted patents; C2 measures *incoming rejection severity* on pending applications. The validation doc's Phase-1 Δ Sharpe ≥ 0.3 gate originally framed Cotropia frequency as a baseline within the same channel; **after Day 1 prior-art read, the channels are seen to be orthogonal in subject and direction**. Δ Sharpe gate is therefore *more* likely to pass — but we conservatively retain the gate to:
1. Force-rule out the case where rejection-severity proxies a Cotropia-style frequency feature (e.g., firms whose applications cite many heavily-rejecting prior-art patents).
2. Force a rigorous demonstration that LLM severity adds beyond *any* simple count-based channel one could cobble together from the same raw text.

---

## 2. Frequency feature replication for the C2 baseline

Even though Cotropia's *subject* differs from C2's, we replicate a **frequency-only counterpart in the C2 channel** as the baseline:

### 2.1 Frequency features (per applicant × month)

For applicant firm F in month M (the cross-section unit C2 uses):

| Feature | Definition | Source |
|---|---|---|
| `oa_count_m` | # office actions issued to F's applications in month M | PAIR documents endpoint, doc_code in {CTNF, CTFR, CTAV, …} |
| `rej_102_count_m` | # times §102 rejection appears in F's office actions in month M | Office action text regex `35 U.S.C. 102` or `§102` |
| `rej_103_count_m` | # §103 rejections | `35 U.S.C. 103` |
| `rej_101_count_m` | # §101 rejections | `35 U.S.C. 101` |
| `rej_112_count_m` | # §112 rejections | `35 U.S.C. 112` |
| `final_share_m` | CTFR / (CTNF + CTFR) | doc_code |
| `pa_uses_m` | # times F's previously-granted patents appear in OTHER firms' rejections in M | secondary — Cotropia-direct proxy, may be partial |

The first six are direct Cotropia-style frequency features extracted from raw text **without** LLM judgment. The seventh (`pa_uses_m`) is the closest direct C2-style proxy of Cotropia's exact channel (granted patents being used as 102/103 prior art); it is included to **defend against the strongest possible Cotropia-direct competing model** and built only if PAIR yields citation links cheaply.

### 2.2 Baseline regression (Step 1 of Day 13–17)

Cross-section panel, monthly:

```
return_{f, m+1..m+12}^{FF5+mom}  =  α_freq
                                  + β_1 · oa_count_{f,m}
                                  + β_2 · rej_102_count_{f,m}
                                  + β_3 · rej_103_count_{f,m}
                                  + β_4 · rej_101_count_{f,m}
                                  + β_5 · rej_112_count_{f,m}
                                  + β_6 · final_share_{f,m}
                                  + β_7 · pa_uses_{f,m}        (if available)
                                  + γ · controls + ε
```

Controls: log market cap, B/M, momentum-12-1, R&D/sales, sector dummies (SIC2). Cluster SE by month. Newey-West 12-lag.

**Sharpe_baseline** = ex-ante long-short quintile portfolio Sharpe formed on the predicted return from this regression alone.

### 2.3 Augmented regression (Step 2)

Add LLM severity features:

| Feature | Definition |
|---|---|
| `sev_102_avg_m` | average §102 LLM severity score (0..1) over F's office actions in M |
| `sev_103_avg_m` | average §103 LLM severity |
| `sev_101_avg_m` | average §101 LLM severity |
| `sev_112_avg_m` | average §112 LLM severity |
| `sev_max_m` | max severity across F's actions in M |
| `sev_2class_substantive_share_m` | share classified as "substantive" in 2-class fallback |

Step 2 regression includes both the frequency block (β_1..β_7) AND the severity block. **Sharpe_full** = Sharpe of the augmented predicted-return quintile portfolio.

### 2.4 Δ Sharpe and the Phase-1 trigger #2 gate

```
Δ Sharpe = Sharpe_full − Sharpe_baseline
```

- **Pass**: Δ Sharpe ≥ 0.3 → C2 production claim. LLM severity adds material alpha beyond Cotropia-style frequency.
- **Fail**: Δ Sharpe < 0.3 → writeup-only freeze. Negative result publishable: "LLM severity does not improve over a frequency-only baseline once the same raw text is exploited via simple counts."
- Robustness: report **partial t-stat of the severity block** (joint Wald) controlling for frequency block, and **bootstrap CI of Δ Sharpe** (B=1000, cluster by month).

### 2.5 Pre-registration constraints

To prevent p-hacking on the Δ Sharpe gate:
- The Step-1 baseline regressors are FROZEN by Day 12 EOD (before LLM batch is fully landed).
- The Step-2 severity regressor list is FROZEN by Day 12 EOD.
- IS / OOS split: IS 2014-2020, OOS 2021-2026. Δ Sharpe reported on **OOS** (or pooled with explicit IS-only sensitivity).
- BH-FDR across the 8 hypotheses (4 severity classes × 2 horizons 6m/12m).

---

## 3. Cotropia-direct sanity check (optional, low-cost)

If PAIR documents endpoint surfaces *which* prior-art patents the examiner cited in each office action (it does, in Form PTO-892), we can construct **F's outgoing-citation frequency** (Cotropia direct) for granted patents F already owns — this is the **literal Cotropia 2025 feature on F's portfolio**. Including it in the baseline closes the loophole that the Δ Sharpe gate could be passed by happenstance ortho­gonality alone.

Effort: Day 12 add-on. Build only if the documents endpoint exposes citation lists in the same response.

---

## 4. Negative-result framing (publishable freeze path)

If Day 17 Δ Sharpe < 0.3, the writeup positions as:

> "Multi-vendor LLM severity classification of USPTO office actions, applied to a R&D-intensive cross-section, does not generate equity alpha beyond a frequency-only baseline derived from the same raw text. The Cotropia-style count channel is sufficient; severity adds noise rather than signal at the cross-section / monthly horizon."

This is a publishable null with three contributions:
1. First financial application of office-action text features (Cotropia 2025 was patent-law).
2. First multi-vendor LLM ensemble on rejection severity (κ ≥ 0.6 finding alone is contributory).
3. Demonstrates that LLM "extension" of a frequency baseline is *not* automatic alpha — a meaningful negative result for the patent-text-NLP literature.

---

## 5. Open spec items for Day 12–17 (not Day 1)

- [ ] Verify PTO-892 citation list extractability in PAIR documents response (Day 3 fetch sanity).
- [ ] Decide IS-OOS pooling vs OOS-only headline at Day 12.
- [ ] Pre-register Step-1 / Step-2 regressor sets in `analysis/preregistration_2026-05-XX.md` by Day 12 EOD.
- [ ] Day-14 mid-checkpoint preliminary Δ Sharpe (1st pass).
- [ ] Day-17 final Δ Sharpe + writeup branch decision.

---

## 6. References

- Cotropia, C.A., & Schwartz, D.L. (2025). "Patents Used in Patent Office Rejections as Indicators of Value." *Journal of Empirical Legal Studies*. DOI: 10.1111/jels.12404. SSRN 3274995.
- Cotropia, C.A., Lemley, M.A., & Sampat, B. (2013). "Do Applicant Patent Citations Matter?" *Research Policy*.
- Lemley, M.A., & Sampat, B. (2012). "Examiner Characteristics and Patent Office Outcomes."
- Kogan, L., Papanikolaou, D., Seru, A., & Stoffman, N. (2017). "Technological Innovation, Resource Allocation, and Growth." *QJE*.
- USPTO MPEP §706 — Examiner training standard for rejection types (101/102/103/112).
- C2 reference validation: `d:/vscode/meta-harness/audits/2026-04-27-uspto-office-action-reference-validation.md` (§7 Cotropia 흡수 risk).
