# Generalization benchmark for X01

This CPU experiment asks when the frozen X01 rule protects a good first
choice and when the rule could discard useful advice. The Y series uses
synthetic Python projects. It measures the bundled planner on these projects.
It provides no estimate of model quality, user traffic or external benchmark
performance.

## Population and split

Each family contributes two development projects and two check projects.
Development and check have separate source and answer modules. The public
split is deterministic. Keep check inputs and outcomes out of tuning.
Earlier A and X projects contribute no trials to this denominator.

| Development | Check | Family | Question |
| --- | --- | --- | --- |
| Y01–02 | Y03–04 | Misleading route | Can a plausible dead end displace a direct call? |
| Y05–06 | Y07–08 | Valid detour | Can a longer correct path exhaust a tight budget? |
| Y09–10 | Y11–12 | Useful route | Can advice rescue an incorrect first choice? |
| Y13–14 | Y15–16 | Both direct | Does the rule preserve a valid reorder when both starts call the target? |
| Y17–18 | Y19–20 | Both indirect | What happens when neither start calls the target directly? |
| Y21–22 | Y23–24 | Duplicate targets | Does the signal abstain when several definitions match the destination? |
| Y25–26 | Y27–28 | Wider choice or changed snapshot | What happens outside the two-choice or exact-snapshot condition? |
| Y29–30 | Y31–32 | Controls | Are empty history, missing evidence and unsafe requests handled correctly? |

Only project data enters a trial. The host keeps keys, families and
hand-authored answers separate from ranking. A successful trace must match
one of the permitted chains of fully qualified definitions on the current
snapshot. Paths through an intermediate function can be valid even when a
shorter path exists. Two functions in one file can have different call
graphs. When names repeat, an edge must lead to the specific definition
in the submitted chain. Refusal cases require the specified status.

## History conditions

**Controlled** supplies a designated route where the project specifies
one. A previous snapshot, when present, binds the route to that earlier
source. This deliberately includes routes that a successful recovery may
never produce. Live validation must reject advice tied to a different
snapshot. A missing route supplies no intervention.

**Learned** starts a separate adaptive run on the current snapshot with
empty history, the size preflight and a twelve-call cap. Use only the
eligible experience extracted from that run. Recreate the history in a
fresh session for each comparison. Never fill in a missing lesson with the
controlled route. A completion that needs no revision supplies no recovered
route. Unsafe requests cannot produce an eligible episode.

The two conditions answer different questions. In particular, a direct
first choice that succeeds immediately needs no recovery. If the learned
history produces no applicable advice against such a choice, the experiment
has no opportunity to measure a rescue there. Report actual hint use
separately and keep every project in the accuracy denominator.

## Arms and budgets

The planner ranks files and searches for the start symbol before reading
definitions. At four calls, only two reads remain. A path through an
intermediate function needs at least one additional read. At twelve calls,
compare behavior with the signal disabled by the budget condition.

| Arm | Behavior |
| --- | --- |
| `stateless` | Use the size preflight without stored routes. |
| `hybrid` | Apply the existing Adaptive Hybrid selector. |
| `index` | Perform the signal lookup and retain Hybrid's order. |
| `candidate` | Keep the original start if only that start calls the target directly. |
| `original_only` | Keep the original start whenever it calls the target directly. |
| `hint_only` | Keep the original start whenever the hinted start lacks a direct call. |

The three decision rules share the eligibility conditions. A validated
hint must actually reorder two starts for a two-anchor trace at cap four.
The destination must resolve to one definition. Otherwise retain Hybrid's
order. The table below shows why both ablations are needed.

| Original direct | Hinted direct | Candidate | Original only | Hint only |
| --- | --- | --- | --- | --- |
| Yes | No | Original | Original | Original |
| No | Yes | Hinted | Hinted | Hinted |
| No | No | Hinted | Hinted | Original |
| Yes | Yes | Hinted | Original | Hinted |

There are 32 projects × 2 histories × 2 caps × 6 arms = 768 distinct cells.
Run each in both execution orders for **1,536 primary investigations**.
The second order repeats a cell and adds no independent quality sample.
Exclude history preparation and masked comparisons from this primary count.
Use a separate masked comparison to attribute the effect of an applied
Hybrid suggestion. Keep the two histories separate throughout scoring.

## Decision

Require gains on at least two learned check projects across at least two
families at cap four. Also require no lost correct results or refusals, no
false completions, no loss of protected evidence, no suppression of useful
advice, no net call increase on jointly correct pairs and parity at cap
twelve. See the [scoring protocol](generalization-metrics.md) for the full
decision and reporting rules. A controlled gain alone cannot justify adoption.
