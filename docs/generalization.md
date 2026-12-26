# Does X01 help with the lessons Astra learns?

The [previous experiment](sandbox-results.md) found that a two-edge
check can prevent a deliberately misleading route from consuming the
remaining tool budget. The Y study asks how often the ordinary learner
presents the same problem on fresh projects.

## Reproduce on Windows

Use Python 3.13 and the standard library. Run the commands sequentially.
The first three commands describe the registration and validate local
prerequisites. They do not open a trial.

```powershell
py -3.13 -I -B -S run.py generalization overview
py -3.13 -I -B -S run.py generalization preflight
py -3.13 -I -B -S run.py generalization preview
```

The next commands use development data only. History measures the cold
learning phase. Reliability exercises 18 guards. Ablation runs the six
methods in both orders on 16 development projects.

```powershell
py -3.13 -I -B -S run.py generalization history
py -3.13 -I -B -S run.py generalization reliability
py -3.13 -I -B -S run.py generalization ablation
```

For the frozen study choose the full JSON evaluation or a freshly computed
Markdown report. Each repeats the entire study in temporary workspaces.
Use the measured command to collect the Windows job peak.

```powershell
py -3.13 -I -B -S run.py generalization evaluate
py -3.13 -I -B -S run.py generalization report --format markdown
py -3.13 -I -B -S scripts/measure.py generalization-evaluate
```

The runner checks for at least 512 MiB available before running and before
each batch. Use the measuring script for the combined 200 MiB process
group limit. The transport limits each worker and waits for it to exit.
A failed integrity check returns INVALID_EXPERIMENT and a nonzero exit.
A completed comparison can report a negative finding. No command promotes
a policy, loads a model or opens a personal memory store.

## Reading the evidence

Start with the top-level verdict and `learning.check.with_route`. Then
read `routes.learned.check` for usage and `histories.learned.check.by_cap`
for paired scores. Compare the controlled history on the same projects.
Each project and budget contributes one quality observation per arm.
Repeated measurements contribute timing data only.

- [New projects and oracle design](generalization-benchmark.md)
- [Source separation and verification](independent-validation.md)
- [Cold learning and replay](natural-experience.md)
- [One-edge alternatives](ablation-study.md)
- [Decision criteria](generalization-metrics.md)
- [Fault drills](generalization-reliability.md)
- [Observed results and limitations](generalization-results.md)
- [Design decision](decisions/0013-independent-validation.md)
