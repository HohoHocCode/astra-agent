# Astra 1.26 · Numbered evidence and citation checks

## Decision recorded before development

Does a local coding assistant give more complete, verifiable answers in one turn
when it can select short, numbered passages instead of counting lines itself?
The control is the unchanged 1.25 BM25 micro brief (v2, no-intent) at
`cbde15e897a7b2ec355110f7e49b511cca6f2325`. The candidate is an opt-in
**pipeline**. It can pack numbered source blocks, recover one unambiguous named
file, request block IDs and resolve only the IDs the model chose. This is not
a test of any one component in isolation. Neither the default Graph ranking
nor the default v1 builder changes.

Develop on synthetic Dev, public Dev and the six **previously seen** live
questions. Do not use any old Check results to tune. Require exact source and
budget checks, deterministic replay, no loss of complete BM25 evidence counts on
either combined public Dev or the previous live questions, and a gain on at
least one of those sets before spending GPU time. Compare fixed ranking and
recovery separately on CPU. Report individual regressions. Use only the new six
for the paired model experiment. Do not train, run generated code, access
external providers or send packets outside this machine.

## Frozen questions

Two independent authors each wrote three private questions, references and
physical line anchors, one per group (behavior, dependency and failure).
Registration validates both pinned snapshots, exact substrings, unique questions
and disjoint (path, line) positions against the 1.24 and 1.25 registers and
the previous live pilot. This does not guarantee concept independence.
The implementation author sees only counts and hashes until the code is frozen.

| Register | Questions | Required lines | SHA-256 of private UTF-8 file |
| --- | ---: | ---: | --- |
| Blinker | 3 | 11 | `57084e6b46c145189912772536d0eef70718911e02812617bdf3db82c258cc57` |
| pyproject-hooks | 3 | 12 | `486da67faccb1e9eae142526404724060f0c68890d73a89f811c421aa6051d5a` |

## Paired inference

- Freeze candidate source, inputs, model settings and scoring before inference.
  Use the same local Qwen4-35B-A3B Boost installation, seed 42, temperature 0,
  thinking disabled, no tools, at most 1,024 generated tokens and one answer
  per arm. No resampling. Keep source samples and raw output private.
- Limit the compact evidence array to 8,192 UTF-8 bytes. Limit system text,
  one LF and the compact brief with trailing LF to 12,288 UTF-8 bytes.
  Account for transport bytes separately. Report actual model tokens.
- Test B1, H1 / H2, B2 / B3, H3 in three sessions. In each session the
  first question runs v2 then v3, the second v3 then v2. No other model work.
  Require existing host and live safety gates, including at least 5.85 GiB
  available before starting. Yield to concurrent work. Only include complete
  pairs with verified release. Report missing pairs and aborted submissions.
- Primary outcome is a complete factual answer with traceable evidence.
  Review facts independently of citation syntax. Require every registered
  position, an actual supporting passage for each material claim and no
  fabricated or irrelevant citations. Ranges must be within the delivered
  evidence, one path per range, at most eight physical lines each. For v2
  accept explicit full paths with line numbers or ranges. For v3 use only
  IDs in a valid reply resolved against the original prompt. Malformed
  outputs and abstentions cannot pass the primary outcome. A mechanical
  location check alone never establishes that a claim follows.
- Separate factual completeness, delivered and cited required lines, format
  failures, abstentions, paired gains and losses, tokens (including reused
  prompt tokens where reported), generation and wall time, available memory,
  device memory and temperature. Use summed per-turn time and total reported
  prompt plus completion tokens for cost comparisons. Flag any increase
  above 10% in either measure independently.
- A promising result requires six released pairs, at least one strict gain
  and no strict or factual loss on any pair. A cost overrun still needs
  review. Keep adoption manual regardless. No extension, tuning or rerun
  based on these six. This small local pilot cannot establish autonomous
  bug-fixing ability or general improvements across repositories.
