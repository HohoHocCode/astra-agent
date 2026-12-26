# Working on Astra

Preserve the user's approval gates and use Vietnamese for collaboration.
The current implementation is Phase 1.10, including CPU source recovery.
Start with docs/handoffs/CURRENT_STATE.md and docs/handoffs/NEXT_STEPS.md.

- Keep tests sequential and run them through `py -3.13 -I -B -S run.py test`.
- Verify agent, demo, doctor, coding, supervisor, cross-process session resume
  and bench after a user-path change. Check runtime check/demo/coding/reliability
  after process changes. Use scripts/measure.py to verify the 200 MiB job budget.
- Restrict the process backend to the bundled worker. Preserve the lease,
  job assignment before startup, listener checks and single read-only retry.
- Limit scripted edits to the disposable calculator and checkout templates.
  Preserve the three-target bound and independent test programs. Prohibit
  shell access, mutable checkpoints, write replay and cache reuse.
- Check project inspect and coding-multi demo, rollback and recovery after
  changes to the checkout workflow. Verify S26–S40 alongside existing cases.
- Check doctor offline, recovery status/demo and S41–S55. Keep the source
  inventory explicit. After committing package inputs, run offline build,
  verify and drill. Keep kits, references and recovery records local.
- Distinguish synthetic fixtures, real model behavior and external benchmark results.
- Do not start a real engine, install dependencies or publish changes as part of
  the CPU fixture workflow. Use separate approval for those operations.
- Preserve existing inference files, locks, safety limits and private evaluation
  material. Never open holdout_tasks.json or eval_sealed_holdout.py. Do not run exp14.
- Keep private paths, personal identity, raw logs and credentials out of tracked files.
- Update the handoff and verification record when the supported workflow changes.
