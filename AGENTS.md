# Working on Astra

Preserve the user's approval gates and use Vietnamese for collaboration.
The repository includes guarded local inference and the optional 1.24 evidence study.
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
- Run S56–S75, project investigate and scripts/measure.py retrieval. Keep
  the registered snapshots read-only and separate from editable fixtures.
  Keep labels outside ranking inputs and never tune on R13–R18.
- Check S76–S100, plan demo and scripts/measure.py planning. Keep the
  planner read-only and task-local. Never tune on P17–P24. Preserve the
  frozen comparison, global budgets and citation invalidation on revisions.
- Run S101–S125 and scripts/measure.py memory. Keep M17–M24 out of
  tuning. Use disposable roots for every test, seed and recovery drill.
  Keep the default off, verify current evidence on every run and exclude
  local experience and backup material from Git and offline source kits.
- Check S126–S150. Run scripts/measure.py with experience, compare and
  workload in sequence. Preserve the E30 erratum and original oracle.
  Never tune on E17–E32. Report paired quality and time together.
  Keep Hybrid opt-in and avoid SQLite on single-choice controls.
- Check S151–S180 and the profile, storage, session, selective,
  storage-reliability and storage-workload jobs in sequence. Use isolated
  stores. Preserve per-task transaction boundaries, read-only access,
  page limits and FULL disk synchronization. Report timing targets
  independently of correctness and disclose any missed threshold.
- Check S181–S210 and run quality, lifecycle, timeline, retention and
  quality-evaluate through scripts/measure.py sequentially. Keep both histories
  separate, score only after execution and never tune on Q check projects.
  Report recovery, abstention and prevention separately. Keep lifecycle
  recommendations dry-run and retain the original memory defaults and schema.
- Check S211–S245 and run scripts/measure.py with analysis-overview,
  analysis-patterns, analysis-causes, analysis-proposals, analysis-experiments
  and analysis-evaluate in sequence. Keep all proposals non-executable.
  Exclude the transfer project from diagnosis. Never tune on the A check
  partition. Count independent origins and report control overhead.
- Check S246–S285 and the sandbox commands in docs/START_VI.md sequentially.
  Report reruns the evaluation. Keep X01 restricted to bundled strategies
  and disposable copies. Separate the three A09 reproductions from the 32
  X projects. Never tune on X check. Preserve the four-call gates and
  twelve-call parity in docs/sandbox-benchmark.md. Check rollback and
  cleanup separately in the 15 fault drills. Keep adoption manual.
- Check S286–S330 and the generalization commands in docs/START_VI.md
  sequentially. Use Dev for history and ablation. Freeze Y inputs, labels,
  policies, measurement code and scoring rules after development checks.
  Only use check in an approved full evaluation. Never tune on Y check.
  Report reruns the full evaluation. Keep learned and controlled histories
  separate. Account for masked comparisons, learning and the 18 reliability
  drills outside the primary count. Preserve the learned check threshold,
  regression gates and twelve-call parity in docs/generalization-metrics.md.
  Keep the ordinary planner and memory defaults unchanged.
- Check S331–S380 and run the search-recovery commands in docs/START_VI.md
  sequentially. Use Dev for diagnosis, simulation and comparison. Freeze Z
  sources, labels, policies, measurement code and scoring after Dev checks.
  Use Check only for approved full evaluations. Never tune on Z Check.
  Both evaluate and report run the full 960 measurements. Keep reliability
  drills separate. Preserve the read-only evidence boundary, the bounded
  index probe, the Adaptive control and the gates in docs/recovery-metrics.md.
  Keep planner defaults unchanged and leave adoption to human review.
- Check S381–S430 and run the recovery-transfer commands in docs/START_VI.md
  sequentially. Preserve the frozen 1.20 worker, strategies and Adaptive control.
  Each of coverage, compare and failures runs 480 Dev trials and 48 parity
  replays. Keep the 24 fault drills separate. Freeze G inputs, labels, policies,
  measurement code and scoring after Dev checks. Never tune on G Check.
  Use evaluate and report only for approved full evaluations. Each starts
  1,440 timed trials and 144 parity replays. Report Mixed Check and Stress
  Check separately. Keep planner defaults unchanged and adoption manual.
  Follow the [workflow](docs/recovery-generalization.md),
  [design](docs/recovery-transfer-benchmark.md) and
  [methodology](docs/recovery-transfer-methodology.md). Record measured
  outcomes in the [results](docs/recovery-transfer-results.md).
- Do not start a real engine, install dependencies or publish changes as part of
  the CPU fixture workflow. Use separate approval for those operations.
- For 1.22 run routes-planning-dev and routes-memory-dev sequentially through
  scripts/measure.py. The route Check design is frozen at 10fcb95. Preserve
  current-source evidence, closed tools, paired controls and disposable stores.
  Run `scripts/route_combo.py dev` separately. Keep the confirmation inputs
  and the composition rules frozen at 8ef11be. Never tune on confirmation.
  Keep any approved GPU work separate from grading and CPU verification.
  Count only ledgers with verified release. Never run a generated solution on
  the host. Keep the local installation, datasets and predictions private.
- Preserve existing inference files, locks, safety limits and private evaluation
  material. Never open holdout_tasks.json or eval_sealed_holdout.py. Do not run exp14.
- Keep private paths, personal identity, raw logs and credentials out of tracked files.
- Update the handoff and verification record when the supported workflow changes.
- For 1.24, keep the optional CLI separate from the standard library CPU runner.
  Preserve the source digests, questions, split and evidence checks in
  [the registered study](docs/repowise-design.md). Never tune on Check.
  Smoke-test a native fixture brief without optional dependencies. Use separate
  approval for real acquisitions, index builds and provider experiments.
  Keep the 1 GiB provider job separate from the 200 MiB core measurement.
  Never send packets or publish raw samples. Real-model work needs a separate
  GPU availability signal. Leave the earlier inference studies paused.
- For 1.25, preserve the v1 packet bytes and the Graph default. Keep
  v2 optional. Read [the fixed-ranking protocol](docs/context-builder-design.md).
  Keep the independent labels out of selection. Use synthetic and public
  Dev inputs for development. Do not tune on Check or load registered
  archives in the dependency-free suite. Smoke-test the v2 CLI, its replay
  and its fallback without external packages. Keep raw samples private.
