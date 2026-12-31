# Astra 1.26 · Can the local model cite its answers?

**Keep numbered evidence opt-in.** On six fresh questions, the local model gave
three complete answers with valid citations using v3 and none using v2.
V3 also lost two factually correct answers, so it failed the [registered
decision rule](context-v3-design.md). It was faster, largely because the
answers were shorter. The results support human review of code excerpts.
They do not establish autonomous maintenance or bug-fixing ability.

[Try the CPU example in Vietnamese](context-v3-guide-vi.md) · [Verification](verification.md)

## Paired local inference

We froze the [protocol](context-v3-design.md) in `4fbe097` before development
and tested `309b5c1`. Two authors prepared three questions each, with 23
required source positions across Blinker and pyproject-hooks. Questions and
positions were disjoint from the earlier registers. The repositories are
familiar. This is a small custom pilot on public code, with private labels.
Its scores have no external leaderboard equivalent.

The control used the unmodified 1.25 BM25 micro brief and line-based response
instructions. The candidate used BM25, v3 with recovery and a structured
response contract. The same Qwen4-35B-A3B Boost installation answered both,
in alternating order, with a 1,024-token output limit, temperature zero, seed
42, no thinking and no tools. The comparison measures the full pipeline.
No candidate used the named-file replacement on these six questions.
The paired harness used the v3 request builder and verifier directly.
The one-question CLI was separately tested in preview and with a test double.

| Across six questions per arm | v2 | v3 |
| --- | ---: | ---: |
| Complete facts with valid supporting citations | 0 | 3 |
| Complete facts ignoring citation errors | 5 | 3 |
| Explicitly incomplete answers | 0 | 2 |
| Questions receiving all required lines | 3 | 3 |
| Required lines delivered | 18/23 | 18/23 |
| Required lines matched by accepted citation syntax | 17/23 | 11/23 |
| Prompt tokens, including any reused input | 12,890 | 14,914 |
| Cached tokens reported | 0 | 0 |
| Generated tokens | 3,478 | 1,041 |
| Total tokens | 16,368 | 15,955 |
| Engine prefill / decode, summed seconds | 38.88 / 112.70 | 42.01 / 35.24 |
| Request wall time, summed seconds | 157.60 | 80.45 |
| Guarded turns, summed seconds | 176.58 | 98.63 |
| Median guarded turn, seconds | 29.53 | 16.75 |
| Median first visible text, seconds | 7.56 | 7.85 |

Total tokens fell **2.5%** and summed guarded time fell **44.1%**.
Neither exceeded the registered +10% cost threshold. Input tokens rose
15.7% while generated tokens fell 70.1%. V3 finished sooner on every pair
but median time to the first visible text increased slightly. Shorter
answers and abstentions contribute to the speedup.

### Inspect the pairs

“Delivered” counts required source positions in the prompt. “Cited” counts
the positions in accepted inline v2 ranges or the IDs of a valid v3 response,
before reviewing the meaning and any extra references. “Full” requires both
factual completeness and a clean, fully supported citation set.

| Case | Arm | Delivered | Cited | Facts | Full | Abstained | Tokens | Guarded s |
| --- | --- | ---: | ---: | --- | --- | --- | ---: | ---: |
| B1 | v2 | 3/3 | 3/3 | Yes | No | No | 2,655 | 35.94 |
| B1 | v3 | 3/3 | 3/3 | Yes | Yes | No | 2,958 | 17.53 |
| B2 | v2 | 2/4 | 1/4 | Yes | No | No | 1,698 | 22.78 |
| B2 | v3 | 2/4 | 0/4 | No | No | Yes | 1,546 | 14.39 |
| B3 | v2 | 2/4 | 2/4 | No | No | No | 3,334 | 29.96 |
| B3 | v3 | 2/4 | 0/4 | No | No | Yes | 3,189 | 17.42 |
| H1 | v2 | 4/4 | 4/4 | Yes | No | No | 2,840 | 28.85 |
| H1 | v3 | 4/4 | 4/4 | Yes | Yes | No | 3,193 | 17.03 |
| H2 | v2 | 3/4 | 3/4 | Yes | No | No | 2,881 | 29.23 |
| H2 | v3 | 3/4 | 0/4 | No | No | No | 2,737 | 16.47 |
| H3 | v2 | 4/4 | 4/4 | Yes | No | No | 2,960 | 29.83 |
| H3 | v3 | 4/4 | 4/4 | Yes | Yes | No | 2,332 | 15.80 |

- **B1, async return, and H1, directory handling.** Both answers in each
  pair were correct on substance. V2 included additional ranges longer
  than eight lines. V3 selected the relevant short blocks.
- **H3, import lookup.** Both explained the branches. V2 cited every
  required line inline, but added two structured evidence ranges of 19 and
  21 lines. One crossed a line absent from its prompt. Counting inline
  ranges alone would give v2 **1/6** instead of **0/6**. This sensitivity
  does not change the adoption decision.
- **B2, representation.** V2 correctly inferred the instance field and
  printed form and acknowledged the missing code. V3 said the trace was
  incomplete and looked for the assignment in the wrong method.
- **H2, metadata.** V2 identified the alias, copy and test assertion.
  V3 invented a wheel build. Both missed the loop immediately before
  the copy. This is the more consequential factual loss.
- **B3, receiver registration.** Neither gave both routing updates.
  V2 asserted the wrong ordering. V3 acknowledged the evidence gap but
  speculated about field names.

V2 included overlong ranges on five answers detectable by the inline
parser, plus the two extra structured citations on H3 found during review.
Three v3 replies violated the contract by putting filenames, IDs or line
references in prose. Two of them were abstentions. Rejected replies get
no validated IDs. Neither arm's line count alone indicates correctness.

### What failed before generation

Both arms ranked every required file and missed the **same five lines**.
The gaps are localized in the excerpts. The v3 prompt stayed inside the
8,192-byte evidence and 12,288-byte model-input limits.

| Case | Missing positions | BM25 file rank | V3 evidence bytes | Excerpt boundary |
| --- | --- | ---: | ---: | --- |
| B2 | `_utilities.py` 33 and 36 | 3 | 2,718 | Ends at 25 |
| H2 | `buildsys.py` 22 | 5 | 6,838 | Starts at 23 |
| B3 | `base.py` 117 and 118 | 1 | 8,192 | Jumps from 98 to 119 |

B2 and H2 left unused space. A larger byte cap alone would not explain
those failures. B3 filled the evidence budget. The same incomplete
inputs led to a correct inference in one arm and an unsupported extra
step or an abstention in the other. Any future investigation of statement
selection should use development data and new evaluation questions.
No post-result weight changes, retries or additional model calls were made.

### Measurement checks

All 12 generations ended normally, returned no tool calls and passed trim.
Three separate releases matched the native logs, with zero active children,
no remaining local key files and no unobserved turns in 692 utilization
samples. Maximum VRAM was **5,100.59 MiB**, maximum GPU temperature **69°C**
and minimum available physical RAM **2.09 GiB**. Startup took 102.70 seconds
across three sessions. Their elapsed times totaled 467.31 seconds, including
admission and shutdown. Resource peaks describe the whole session across both arms.

Semantic review used shuffled aliases without version labels. The first
display pass stripped a Python unpacking operator from both B1 answers.
A second read preserving the original operators corrected both factual
ratings. Model outputs were unchanged. A separate review checked the raw
answers and citations against the registered references. Independent
readback reproduced every prompt and request hash and checked 1,452
delivered line positions. AI agents performed the reviews. Formatting can
reveal response style, and a human expert has yet to adjudicate the scores.

## CPU development results

Each cell shows questions with all required lines, then individual lines
delivered. The middle column freezes the v2 file ranking. Recovery can
replace at most the final file. The previous local questions were available
during development and are excluded from the fresh pilot.

| Development data | v2 | Numbered, fixed files | Numbered + recovery |
| --- | ---: | ---: | ---: |
| Synthetic BM25 | 19/24 · 68/80 | 22/24 · 73/80 | 22/24 · 73/80 |
| Synthetic Graph | 19/24 · 68/80 | 22/24 · 73/80 | 22/24 · 73/80 |
| Public BM25 | 10/16 · 43/59 | 12/16 · 49/59 | 13/16 · 50/59 |
| Public Graph | 12/16 · 46/59 | 14/16 · 53/59 | 14/16 · 53/59 |
| Previous six, BM25 | 4/6 · 14/18 | 5/6 · 16/18 | 6/6 · 18/18 |
| Previous six, Graph | 3/6 · 13/18 | 3/6 · 13/18 | 4/6 · 15/18 |

No previously delivered required position was lost on these development
inputs. Public BM25 preparation took 0.558 / 0.631 / 0.615 seconds in one
sequential run, with mean prompt sizes of 9,558 / 8,604 / 8,615 bytes.
The CPU comparison peaked at 20.12 MiB. Run `scripts/verified_context_dev.py`
for the synthetic data or add `--public-dev` with both pinned archives already
present. Model weights, private questions, responses, prompts, archives and
hardware logs are excluded from Git and the offline source kit.
