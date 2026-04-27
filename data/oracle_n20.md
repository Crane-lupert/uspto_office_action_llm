# n=20 Oracle Pilot — Severity Classification Gold Standard

- **Schema**: 4-class (MPEP §706: 101/102/103/112) + 2-class fallback (substantive/procedural)
- **Author**: hand-crafted by claude meta-harness for Project C2 Day 4 oracle pilot
- **Status**: initial 10 of 20 (remaining 10 to be sampled from real fetched OAs Day 5)
- **Use**: Day 6 Fleiss κ measurement against 3-vendor LLM ensemble (Phase 0 trigger #3 gate ≥ 0.6)

Each sample is a realistic synthetic Office Action excerpt with a hand-assigned ground-truth label set. The samples deliberately cover the canonical taxonomy plus ambiguous edge cases that stress the κ.

---

## Format

Each sample has frontmatter and body:
```yaml
id: oracle_NNN
expected_4class:
  is_final: false
  rejections:
    "101": {present: false, severity: 0.0}
    "102": {present: false, severity: 0.0}
    "103": {present: true,  severity: 0.6}
    "112": {present: false, severity: 0.0}
expected_2class:
  is_final: false
  buckets:
    substantive: {present: true,  severity: 0.6}
    procedural:  {present: false, severity: 0.0}
notes: hand-author rationale
```
followed by the synthetic Office Action excerpt under a `## Body` heading.

---

## oracle_001 — pure §103, single combination, mild

```yaml
id: oracle_001
expected_4class:
  is_final: false
  rejections:
    "101": {present: false, severity: 0.0}
    "102": {present: false, severity: 0.0}
    "103": {present: true,  severity: 0.4}
    "112": {present: false, severity: 0.0}
expected_2class:
  is_final: false
  buckets:
    substantive: {present: true,  severity: 0.4}
    procedural:  {present: false, severity: 0.0}
notes: 8 of 12 claims rejected, single 2-reference combination, allowance hint for 4 — moderate.
```

### Body
DETAILED ACTION

Claims 1-8 are rejected under 35 U.S.C. § 103 as being unpatentable over Anderson (US 11,234,567) in view of Garcia (US 10,876,543). Anderson teaches a thermal management subsystem with a coolant manifold; Garcia teaches a phase-change material layer. It would have been obvious to substitute Garcia's phase-change layer into Anderson's manifold to provide enhanced heat capacity. Claims 9-12 are objected to as being dependent upon a rejected base claim, but would be allowable if rewritten in independent form.

This is a Non-Final Rejection.

---

## oracle_002 — pure §101 Alice, all claims, final, severe

```yaml
id: oracle_002
expected_4class:
  is_final: true
  rejections:
    "101": {present: true,  severity: 0.85}
    "102": {present: false, severity: 0.0}
    "103": {present: false, severity: 0.0}
    "112": {present: false, severity: 0.0}
expected_2class:
  is_final: true
  buckets:
    substantive: {present: false, severity: 0.0}
    procedural:  {present: true,  severity: 0.85}
notes: all 14 claims rejected on §101 with no surviving claim, examiner cites no inventive concept; severe.
```

### Body
DETAILED ACTION

Claims 1-14 are rejected under 35 U.S.C. § 101 because the claimed invention is directed to a judicial exception (an abstract idea — organizing financial transactions) without significantly more. Under the 2019 Revised Patent Subject Matter Eligibility Guidance and Alice / Mayo two-step framework, the claims recite generic computer functions (a processor, a memory, a network interface) executing the abstract idea, which do not amount to an inventive concept. The dependent claims add merely insignificant extra-solution activity.

This is a FINAL REJECTION.

---

## oracle_003 — §112(b) indefiniteness, single phrase, easily fixable

```yaml
id: oracle_003
expected_4class:
  is_final: false
  rejections:
    "101": {present: false, severity: 0.0}
    "102": {present: false, severity: 0.0}
    "103": {present: false, severity: 0.0}
    "112": {present: true,  severity: 0.15}
expected_2class:
  is_final: false
  buckets:
    substantive: {present: false, severity: 0.0}
    procedural:  {present: true,  severity: 0.15}
notes: routine drafting fix — examiner explicitly recommends the amendment.
```

### Body
DETAILED ACTION

Claim 1 is rejected under 35 U.S.C. § 112(b) as being indefinite. The phrase "substantially aligned with" lacks a clear bound — the specification does not provide a numerical or otherwise objective benchmark by which "substantially" can be measured. Applicant is encouraged to amend claim 1 to recite a numerical tolerance (for example, "within 10 degrees of") consistent with paragraph [0042] of the specification.

This is a Non-Final Rejection.

---

## oracle_004 — §102 anticipation, narrow, single reference

```yaml
id: oracle_004
expected_4class:
  is_final: false
  rejections:
    "101": {present: false, severity: 0.0}
    "102": {present: true,  severity: 0.55}
    "103": {present: false, severity: 0.0}
    "112": {present: false, severity: 0.0}
expected_2class:
  is_final: false
  buckets:
    substantive: {present: true,  severity: 0.55}
    procedural:  {present: false, severity: 0.0}
notes: single-reference §102 on independent claim — strong but specific to claim 1.
```

### Body
DETAILED ACTION

Claim 1 is rejected under 35 U.S.C. § 102(a)(1) as being anticipated by Park (US 9,654,321). Park discloses each and every limitation of claim 1, including the recited (a) photonic emitter, (b) wavelength-selective filter positioned downstream of the emitter, and (c) detector aligned to the filter output. See Park column 4 lines 12-38 and Figure 3.

This is a Non-Final Rejection.

---

## oracle_005 — multiple grounds: §102 + §103 + §112, severe combination

```yaml
id: oracle_005
expected_4class:
  is_final: true
  rejections:
    "101": {present: false, severity: 0.0}
    "102": {present: true,  severity: 0.7}
    "103": {present: true,  severity: 0.6}
    "112": {present: true,  severity: 0.4}
expected_2class:
  is_final: true
  buckets:
    substantive: {present: true,  severity: 0.85}
    procedural:  {present: false, severity: 0.0}
notes: triple-ground rejection — severe overall, mostly substantive.
```

### Body
DETAILED ACTION

Claims 1-5 are rejected under 35 U.S.C. § 102(a)(2) as being anticipated by Mueller (US 11,000,123).

Claims 6-12 are rejected under 35 U.S.C. § 103 as being unpatentable over Mueller in view of Lin (US 10,500,400).

Claim 13 is rejected under 35 U.S.C. § 112(a) as failing the written-description requirement. The specification describes only a thermoplastic embodiment, but claim 13 recites "any polymeric material," which is broader than what is supported.

This is a FINAL REJECTION.

---

## oracle_006 — §103 with explicit teaching-suggestion-motivation, moderate

```yaml
id: oracle_006
expected_4class:
  is_final: false
  rejections:
    "101": {present: false, severity: 0.0}
    "102": {present: false, severity: 0.0}
    "103": {present: true,  severity: 0.5}
    "112": {present: false, severity: 0.0}
expected_2class:
  is_final: false
  buckets:
    substantive: {present: true,  severity: 0.5}
    procedural:  {present: false, severity: 0.0}
notes: examiner cites motivation-to-combine; moderate severity.
```

### Body
DETAILED ACTION

Claims 1-7 are rejected under 35 U.S.C. § 103 over Tanaka (US 9,123,789) in view of Patel (US 10,234,567). Tanaka teaches a battery management circuit with state-of-charge estimation; Patel teaches a temperature-compensation lookup table. The motivation to combine arises from Tanaka column 6 lines 22-30, which expressly suggests temperature compensation as a design improvement.

This is a Non-Final Rejection.

---

## oracle_007 — §101 Mayo (natural phenomenon), severe

```yaml
id: oracle_007
expected_4class:
  is_final: false
  rejections:
    "101": {present: true,  severity: 0.7}
    "102": {present: false, severity: 0.0}
    "103": {present: false, severity: 0.0}
    "112": {present: false, severity: 0.0}
expected_2class:
  is_final: false
  buckets:
    substantive: {present: false, severity: 0.0}
    procedural:  {present: true,  severity: 0.7}
notes: Mayo natural-phenomenon line of cases; non-final but examiner shows no clear path forward.
```

### Body
DETAILED ACTION

Claims 1-9 are rejected under 35 U.S.C. § 101 because the claims are directed to a natural phenomenon (the correlation between marker X and disease Y) without significantly more. Under the Mayo / Myriad framework, conventional measurement of a naturally occurring biomarker, even with a generic computer step, does not transform a natural phenomenon into a patent-eligible application.

This is a Non-Final Rejection.

---

## oracle_008 — §112(a) enablement, broad scope, severe

```yaml
id: oracle_008
expected_4class:
  is_final: false
  rejections:
    "101": {present: false, severity: 0.0}
    "102": {present: false, severity: 0.0}
    "103": {present: false, severity: 0.0}
    "112": {present: true,  severity: 0.7}
expected_2class:
  is_final: false
  buckets:
    substantive: {present: true,  severity: 0.7}
    procedural:  {present: false, severity: 0.0}
notes: §112(a) enablement — substantive technical-merit issue, not mere drafting.
```

### Body
DETAILED ACTION

Claim 1 is rejected under 35 U.S.C. § 112(a) as failing to comply with the enablement requirement. The claim recites a "wireless communication system operable across all radio-frequency bands," but the specification enables only the 2.4 GHz and 5 GHz bands, with no working examples or guidance for sub-GHz or millimeter-wave implementations. Undue experimentation would be required to practice the full claimed scope.

This is a Non-Final Rejection.

---

## oracle_009 — restriction-only / no rejection on the merits

```yaml
id: oracle_009
expected_4class:
  is_final: false
  rejections:
    "101": {present: false, severity: 0.0}
    "102": {present: false, severity: 0.0}
    "103": {present: false, severity: 0.0}
    "112": {present: false, severity: 0.0}
expected_2class:
  is_final: false
  buckets:
    substantive: {present: false, severity: 0.0}
    procedural:  {present: false, severity: 0.0}
notes: restriction requirement only — no §-grounds at all.
```

### Body
DETAILED ACTION

Restriction is required between Group I (claims 1-12, drawn to a method) and Group II (claims 13-20, drawn to an apparatus). The two groups are distinct because the apparatus claims do not require performance of the method steps; the method steps could be performed using a structurally distinct apparatus. Applicant is requested to elect a single group for examination.

---

## oracle_010 — §103 with secondary considerations rebuttal anticipated, mild

```yaml
id: oracle_010
expected_4class:
  is_final: false
  rejections:
    "101": {present: false, severity: 0.0}
    "102": {present: false, severity: 0.0}
    "103": {present: true,  severity: 0.3}
    "112": {present: false, severity: 0.0}
expected_2class:
  is_final: false
  buckets:
    substantive: {present: true,  severity: 0.3}
    procedural:  {present: false, severity: 0.0}
notes: 3 of 18 claims rejected, narrow §103 — most claims survive, mild.
```

### Body
DETAILED ACTION

Claims 4, 9, and 17 are rejected under 35 U.S.C. § 103 as being unpatentable over Russo (US 9,800,123) in view of Chen (US 10,234,888). The remaining claims (1-3, 5-8, 10-16, 18) are allowable. Russo teaches a fluid-dynamic seal; Chen teaches a thermal compensation ring; their combination renders the subject matter of claims 4, 9, and 17 obvious.

This is a Non-Final Rejection.

---

## Phase 0 trigger #3 measurement plan (Day 6)

For each oracle sample, run 3 vendors (Opus 4.7 / Sonnet 4.7 / Llama-3.3-70B) under the 4-class schema. For each sample, derive a ratings vector — one label per vendor, where the *primary* label is the §-class with highest severity (ties broken by ordering 103 > 102 > 112 > 101). Compute Fleiss κ over the 10 (and ultimately 20) samples × 3 raters.

Threshold: Fleiss κ ≥ 0.6 → Day 7 kill-gate metric #3 PASS.
Fallback: if κ < 0.6 on 4-class, re-rate under 2-class schema; expect κ ≥ 0.7 on the coarser substantive/procedural buckets (validation §4.5.4).

---

## Day 5 expansion plan (10 → 20)

The remaining 10 oracle samples will be drawn from the first-100 fetched office actions (Day 5 task) so the oracle reflects the actual distribution. Synthetic 1-10 above keep the canonical taxonomy coverage; real 11-20 will give us realistic boilerplate / scanned-PDF noise samples.
