# Planning a read-only investigation

A store and a courier both implement `line_price`. For P11, the ranking
favors the courier, but its function reaches weight calculation instead of
quantity validation. The planner follows the calls, discards that branch and
checks the store definition. Try the example from the source root on Windows.

```powershell
py -3.13 -I -B -S run.py plan create --task P11
py -3.13 -I -B -S run.py plan validate --task P11
py -3.13 -I -B -S run.py plan demo --scenario replan
py -3.13 -I -B -S run.py plan graph --task P11 --executed
```

```mermaid
flowchart TD
    Rank[Rank candidates] --> Lookup[Resolve definitions]
    Lookup --> Parcel[Read parcel pricing]
    Parcel --> Weight[Read weight calculation]
    Weight -. Missing link .-> Shop[Read shop pricing]
    Lookup --> Shop
    Shop --> Validate[Verify positive quantity]
    Validate --> Finish[Check objective and citations]
```

## Reading the output

`create`, `validate` and `graph` regenerate a plan from a registered task
without tool calls. The last command returns Mermaid in the JSON field
`mermaid`. Adding `--executed` runs the task and includes replacement IDs.
`run` returns structured transitions, observations, tool result sizes, citation
IDs, call sites, an ordered chain and a final status. The status must be
`completed` and `verified` must be true for a positive result. A blocked
single task exits nonzero. The evaluator treats correct refusals separately.

```powershell
py -3.13 -I -B -S run.py plan run --task P13
py -3.13 -I -B -S run.py plan run --task P13 --policy static
py -3.13 -I -B -S run.py plan run --task P13 --calls 4
```

The static command intentionally stops when the module response is too large.
Four calls select Fixed unless explicitly overridden. Other budgets use
Adaptive by default. The evaluated ceilings are four and twelve calls.

## Scope

All sources and plan states live in memory. There is no model, general
repository path, shell, write permission or planner checkpoint. The grammar
accepts a small set of English forms with named symbols. A future model
planner would need a separate reviewed adapter and live-model checks.

[Decomposition](task-decomposition.md) · [Validation](plan-validation.md) ·
[Evidence](evidence-verification.md) · [Replanning](adaptive-replanning.md) ·
[Evaluation](planning-evaluation.md) · [Results](planning-results.md)
