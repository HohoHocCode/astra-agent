# Isolating two interventions

| Evaluation policy | Current size preflight | Learned first choice |
| --- | --- | --- |
| Off | No | No |
| Stateless | Yes | No |
| Route | No | Yes |
| Hybrid | Yes | Yes |
| General (1.13) | Only with eligible symbol advice | Yes |

Route is an internal ablation. Only Hybrid adds a new public planner
option. Compare Hybrid to Stateless to isolate the added value of a
route. Compare it to Route to measure the size check. General can use
other symbol observations, so it is a separate historical reference.

## Constraints

- Require the same project, snapshot, intent and anchors, compatible
  contract, usable evidence reference and one undisputed choice.
- Move only a target already returned by current search. Recheck the
  current module size before narrowing a scope read.
- Keep the database schema, hint budget, allowed tools, four-call default
  and proof requirements unchanged. Stateless choices create no usage row.
- Hybrid skips both lookup and persistence on single-choice controls.
  On an eligible ambiguous task, explicit learn can record an episode.
  Only a verified recovery can contribute a strategy.
- Read-only mode preserves the database. A previously recorded strategy
  never provides a citation for the next answer.

The [cost study](experience-cost-analysis.md) measures the whole session.
The [grid](experience-results.md) isolates paired read-only decisions.
A recovery can hit the per-step retry limit before learning a route.
Keep those misses visible when assessing coverage.
