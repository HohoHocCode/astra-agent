# Plan contracts and stopping conditions

The [immutable schema](../src/astra/plan_schema.py) is `astra.plan.v1`.
Generated plans and every revision pass through [validation](../src/astra/plan_validator.py)
before dispatch. The validator checks the version, permission set, goal shape,
unique IDs, allowed actions, required evidence type, dependencies, cycles,
root and final join. Every active step must be an ancestor of verification.
The scheduler admits a skipped prerequisite only after a verified early endpoint.

| Boundary | Limit |
| --- | ---: |
| Distinct step IDs including replacements | 12 |
| Tool requests including cached calls | 12 |
| Attempts for one step | 2 |
| Revisions | 2 |
| Sequential task deadline | 60 s |
| Serialized Agent request | 65,536 bytes |
| Tool response | 16,384 bytes |
| Retained definition text | 16,384 bytes |

The time budget applies to the run with a prepared index. It is checked
between operations. It cannot preempt a Python operation already running.
Source text is counted over the union of overlapping definition ranges.
The Agent accounts for the complete request separately, including metadata,
tool schemas and previous observations. Internal checks do not consume tool
calls. A revision never resets counters or the deadline.

| Status | Meaning |
| --- | --- |
| `completed` | The chain or requested definitions satisfy the static contract |
| `unsafe_task` | Disallowed request refused before dispatch |
| `insufficient_evidence` | A required definition, relation or supported request form is missing |
| `budget_exhausted` | A call, time, size, step or recovery limit prevented completion |
| `no_progress` | No legal next step or a repeated read on the same route |
| `snapshot_changed` | Snapshot identity check failed |

The plan is built by trusted code. The validator is not an external plan
deserializer or an operating-system sandbox.
