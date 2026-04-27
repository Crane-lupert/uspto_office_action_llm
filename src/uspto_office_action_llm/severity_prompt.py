"""MPEP §706 rejection severity classification prompts.

Two schemas, registered ahead of time so we can fall back from the
4-class to the 2-class formulation if Day 6 Fleiss κ < 0.6 (Phase 0
trigger #3).

4-class (primary):
  101 — subject-matter eligibility
  102 — anticipation / novelty
  103 — obviousness
  112 — written description / enablement / definiteness

2-class (fallback):
  substantive — 102 / 103 / 112 implementation issues that bear on the
                technical merit of the claimed invention
  procedural  — 101 / 112-specification issues that primarily concern
                drafting and patent-eligibility framing

Severity is a 0–1 ordinal: 0 = routine, easily addressed; 1 = severe,
likely fatal at minimum requires major claim amendment. The LLM returns
both the *class set* (multi-label across §-codes) and a per-class
severity score.

The schema is anchored to MPEP §706 / §2106 / §2141 / §2161 — these are
USPTO examiner training standards, not the model's prior. The LLM is
instructed to map examiner-cited language to schema, not to opine.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


SEVERITY_SCHEMA_VERSION = "v1"

CLASS_4_CODES = ("101", "102", "103", "112")
CLASS_2_LABELS = ("substantive", "procedural")


SYSTEM_PROMPT_4CLASS = """You are a USPTO patent-examiner-trained assistant.
You read the substantive reasoning of an Office Action (the "DETAILED
ACTION" section) and identify which 35 U.S.C. rejection types appear
and how severe each one is. You DO NOT opine on patentability — you
map examiner-cited language to the MPEP §706 schema.

Schema (4-class, per MPEP §706):
  101 — subject-matter eligibility (Mayo/Alice framework, MPEP §2106)
  102 — anticipation / novelty (single reference disclosure, MPEP §2131)
  103 — obviousness (combination of references, MPEP §2141)
  112 — written description / enablement / definiteness (MPEP §2161 ff.)

For each of the four codes, return:
  present:    boolean — does the examiner explicitly cite this section?
  severity:   float in [0.0, 1.0] — 0 = routine / easily-addressed
              boilerplate (e.g., minor claim-language clarification),
              1 = severe / likely fatal (e.g., full-claim-set rejection
              with multiple compelling prior-art references and no
              evident workaround). 0.5 means "moderately serious".
  rationale:  one short sentence pointing to the examiner's specific
              cited language.

Output format: a single JSON object, no prose, no code fences.

{
  "schema_version": "v1",
  "is_final": true | false | null,
  "rejections": {
    "101": {"present": false, "severity": 0.0, "rationale": ""},
    "102": {"present": false, "severity": 0.0, "rationale": ""},
    "103": {"present": false, "severity": 0.0, "rationale": ""},
    "112": {"present": false, "severity": 0.0, "rationale": ""}
  }
}

If a section is not present, severity must be 0.0 and rationale "".
If you cannot read the text well enough to classify, return all four
present=false and add "_reader_failure": true at the top level."""


SYSTEM_PROMPT_2CLASS = """You are a USPTO patent-examiner-trained assistant.
You read the DETAILED ACTION section of an Office Action and assign
the rejection to one or both of two coarse buckets:

  substantive — concerns the technical merit of the claimed invention
                (typically §102 anticipation, §103 obviousness, §112
                enablement / written description / scope-of-enablement).
                Resolution usually requires non-trivial claim
                amendment or argument on the merits.
  procedural  — concerns drafting / framing (typically §101
                subject-matter eligibility under Mayo/Alice, §112(b)
                indefiniteness over claim language clarity, formality
                rejections). Resolution is often achievable by
                claim-language adjustment.

For each bucket, return:
  present:   boolean
  severity:  float in [0.0, 1.0]
  rationale: one short sentence

Output: single JSON object, no prose:

{
  "schema_version": "v1-2class",
  "is_final": true | false | null,
  "buckets": {
    "substantive": {"present": false, "severity": 0.0, "rationale": ""},
    "procedural":  {"present": false, "severity": 0.0, "rationale": ""}
  }
}"""


# Few-shot exemplars — synthesized to anchor each schema. These are
# hand-crafted (not real USPTO actions) and cover the canonical cases.
FEWSHOT_4CLASS = [
    (
        # User input
        """DETAILED ACTION

Claims 1-15 are rejected under 35 U.S.C. § 103 as being unpatentable
over Smith et al. (US 9,876,543) in view of Wong (US 10,123,456). It
would have been obvious to one of ordinary skill in the art to combine
the modulation scheme of Smith with the encoding of Wong to achieve the
claimed signal recovery. Claim 16 is allowable.

This is a Non-Final Rejection.""",
        # Assistant output
        """{"schema_version":"v1","is_final":false,"rejections":{"101":{"present":false,"severity":0.0,"rationale":""},"102":{"present":false,"severity":0.0,"rationale":""},"103":{"present":true,"severity":0.6,"rationale":"§103 over two specific references (Smith + Wong) with explicit combination motivation; 15 of 16 claims rejected, one allowable so partial workaround exists."},"112":{"present":false,"severity":0.0,"rationale":""}}}""",
    ),
    (
        """DETAILED ACTION

Claims 1-10 are rejected under 35 U.S.C. § 101 as being directed to a
judicial exception (an abstract idea — organizing human activity)
without significantly more (Alice step 2). The recited generic computer
elements do not amount to an inventive concept.

This is a FINAL REJECTION.""",
        """{"schema_version":"v1","is_final":true,"rejections":{"101":{"present":true,"severity":0.85,"rationale":"§101 Alice 2-step rejection of all 10 claims, examiner finds no inventive concept; final action."},"102":{"present":false,"severity":0.0,"rationale":""},"103":{"present":false,"severity":0.0,"rationale":""},"112":{"present":false,"severity":0.0,"rationale":""}}}""",
    ),
    (
        """DETAILED ACTION

Claims 1-5 are rejected under 35 U.S.C. § 112(b) as indefinite. The
phrase "approximately suitable" in claim 1 lacks a clear bound. The
claim should be amended to recite a numerical or otherwise objective
metric.

This is a Non-Final Rejection.""",
        """{"schema_version":"v1","is_final":false,"rejections":{"101":{"present":false,"severity":0.0,"rationale":""},"102":{"present":false,"severity":0.0,"rationale":""},"103":{"present":false,"severity":0.0,"rationale":""},"112":{"present":true,"severity":0.2,"rationale":"§112(b) indefiniteness on a single phrase, examiner suggests an obvious amendment; routine."}}}""",
    ),
]

FEWSHOT_2CLASS = [
    (
        FEWSHOT_4CLASS[0][0],
        """{"schema_version":"v1-2class","is_final":false,"buckets":{"substantive":{"present":true,"severity":0.6,"rationale":"§103 obviousness combination over two references, 15 of 16 claims rejected — substantive merit issue."},"procedural":{"present":false,"severity":0.0,"rationale":""}}}""",
    ),
    (
        FEWSHOT_4CLASS[1][0],
        """{"schema_version":"v1-2class","is_final":true,"buckets":{"substantive":{"present":false,"severity":0.0,"rationale":""},"procedural":{"present":true,"severity":0.85,"rationale":"§101 Alice rejection of all 10 claims, final — eligibility framing issue."}}}""",
    ),
    (
        FEWSHOT_4CLASS[2][0],
        """{"schema_version":"v1-2class","is_final":false,"buckets":{"substantive":{"present":false,"severity":0.0,"rationale":""},"procedural":{"present":true,"severity":0.2,"rationale":"§112(b) indefiniteness on single phrase, routine drafting fix."}}}""",
    ),
]


@dataclass(frozen=True)
class PromptBundle:
    schema: Literal["4class", "2class"]
    system: str
    fewshot: list[tuple[str, str]]


def build_prompt(schema: Literal["4class", "2class"] = "4class") -> PromptBundle:
    if schema == "4class":
        return PromptBundle(
            schema="4class", system=SYSTEM_PROMPT_4CLASS, fewshot=list(FEWSHOT_4CLASS)
        )
    if schema == "2class":
        return PromptBundle(
            schema="2class", system=SYSTEM_PROMPT_2CLASS, fewshot=list(FEWSHOT_2CLASS)
        )
    raise ValueError(f"Unknown schema: {schema!r}")


def messages_for(detailed_text: str, schema: Literal["4class", "2class"] = "4class") -> list[dict]:
    """Render the OpenAI-compatible messages list for a single OA text."""
    bundle = build_prompt(schema)
    msgs: list[dict] = [{"role": "system", "content": bundle.system}]
    for user_text, assistant_json in bundle.fewshot:
        msgs.append({"role": "user", "content": user_text})
        msgs.append({"role": "assistant", "content": assistant_json})
    msgs.append({"role": "user", "content": detailed_text})
    return msgs
