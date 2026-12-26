# What Astra actually learned

A reminder to try a different definition first can help within a small tool
budget. Whether Astra would learn the wrong reminder in the first place is
a separate empirical question. The Y protocol measures both.

## Learned history

1. Start one empty in-memory session per project, including projects that
   will have no usable history. Use the current files and the original query.
   Run the ordinary Adaptive planner with the size preflight and a 12-call cap.
2. Check the trace, live sources and tool limits. Use the existing
   [extractor](../src/astra/experience_extractor.py) and the normal
   [record path](../src/astra/memory_policy.py). An unsafe or unknown
   request gets no episode. A failed search can record a failure without
   creating a strategy. A first-attempt success can also yield no strategy.
3. Bind the actual episode to its project, snapshot and goal. The trial bank
   exists only in host RAM. A changed episode or project is rejected.
   Recreate the same record in a new SQLite memory session for each arm
   that uses history. Keep Stateless empty. Simulate recall one day later.
4. Check the database contents and write counter before and after every
   decision. Close the session. Fresh sessions prevent test order from
   feeding future runs. Identifiers and timestamps are local to the run.
   The oracle never picks, adds or edits a strategy.

A successful recovery from an incorrect starting branch can produce
`prefer_candidate`. The active strategy must match the project, goal and
snapshot. With a short direct proof and a correct first choice, there is
usually no recovery from which to learn a competing route. A zero count of
harmful suggestions therefore needs an opportunity count alongside it.

## Controlled history

A designated route can instead be injected using the existing sandbox
seed mechanism. It is bound to the supplied older source when present.
The worker never receives a learned episode in this condition. A controlled
mistake demonstrates the behavior of the guard when a fault is present.
Its frequency is an experimental choice.

## Reading coverage

Use `learning.check.with_route` over `cold_runs` for project coverage.
`routes.learned.check` and `routes.controlled.check` count each project
and cap once. Retrieval, application and intervention rates use all pairs.
Helpful and harmful rates use the applied Hybrid suggestions, including
neutral or unresolved masks in the denominator. Prevention uses only
harmful suggestions. A zero denominator yields JSON null. A null prevention
rate is different from a measured failure to prevent harm.

The setup cost of cold learning, repeated in-memory reconstruction, masked
decisions and primary decisions is reported separately. Replaying a
stored episode is excluded from the decision timer. No personal store,
model, remote account or inference quota is involved.
