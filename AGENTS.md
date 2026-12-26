# Working on Astra

Preserve the user's approval gates and use Vietnamese for collaboration.
The current implementation is Phase 1.8, including a Windows CPU worker.
Start with docs/handoffs/CURRENT_STATE.md and docs/handoffs/NEXT_STEPS.md.

- Keep tests sequential and run them through `py -3.13 -I -B -S run.py test`.
- Verify agent, demo, doctor, coding, supervisor, cross-process session resume
  and bench after a user-path change. Check runtime check/demo/coding/reliability
  after process changes. Use scripts/measure.py to verify the 200 MiB job budget.
- Restrict the process backend to the bundled worker. Preserve the lease,
  job assignment before startup, listener checks and single read-only retry.
- Limit edits by the scripted agent to the disposable calculator. Keep the
  fixed test program and prohibit shell access, mutable checkpoints and cache reuse.
- Distinguish synthetic fixtures, real model behavior and external benchmark results.
- Do not start a real engine, install dependencies or publish changes as part of
  the CPU fixture workflow. Use separate approval for those operations.
- Preserve existing inference files, locks, safety limits and private evaluation
  material. Never open holdout_tasks.json or eval_sealed_holdout.py. Do not run exp14.
- Keep private paths, personal identity, raw logs and credentials out of tracked files.
- Update the handoff and verification record when the supported workflow changes.
