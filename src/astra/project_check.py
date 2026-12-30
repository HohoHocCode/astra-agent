"""Pre-registered retry comparison on ten additional Python projects."""
from __future__ import annotations

import math

from . import feedback, polyglot
from .ledgers import read_run
from .protocol import require

WAVES = ("wave1", "wave2")
POLICIES = ("prior", "redraft")


def assignment(key, wave):
    """Assign by original position. Removing first-pass successes never shifts a split."""
    require(key in polyglot.PROJECTS and wave in WAVES, "project_assignment")
    position = tuple(polyglot.PROJECTS).index(key)
    fresh = (position % 4 in (1, 2)) != (wave == "wave2")
    mode = (feedback.FRESH if fresh else feedback.SPLITS)[position % 2]
    return POLICIES[int(fresh)], mode


def examples(files, wave, selected):
    previous, failed = feedback.notes(files, confirm=True)
    keys = list(failed) if selected is None else selected
    require(keys and keys == [k for k in failed if k in keys], "revision_scope")
    inputs = {p.key: p for p in polyglot.prompts(confirm=True)}
    # Both turns see the same visible methods. Do not send any grader details.
    return [feedback.second(inputs[k], previous[k], {}, assignment(k, wave)[1], confirm=True)
            for k in keys]


def collect(files, wave):
    require(wave in WAVES and 0 < len(files) <= len(polyglot.PROJECTS), "project_coverage")
    originals, samples = None, {}
    for filename in files:
        require(filename.startswith("revise-"), "revision_ledger")
        for item in read_run(filename)[1]:
            k, info = item["case"], item["result"]
            require(k in polyglot.PROJECTS and k not in samples and len(item["rows"]) == 1
                    and info.get("ok") is True and info.get("reason") == "ungraded"
                    and info.get("mode") == wave and type(info.get("originals")) is list
                    and type(info.get("prediction")) is str
                    and len(info["prediction"].encode()) <= 65536
                    and info.get("exposure") == assignment(k, wave)[1], "project_record")
            if originals is None:
                originals = info["originals"]
            require(info["originals"] == originals, "mixed_revisions")
            samples[k] = item
    require(originals and samples, "project_coverage")
    return originals, samples


def cost(samples):
    rows = [s["rows"][0] for s in samples]
    require(all(all(type(r.get(k)) is int and r[k] >= 0
                    for k in ("prompt", "generated", "cached"))
                and r["cached"] <= r["prompt"]
                and type(r.get("total_s")) in (float, int) and 0 < r["total_s"] < math.inf
                for r in rows), "project_cost")
    return dict(requests=len(rows), **{k: sum(r[k] for r in rows)
                for k in ("prompt", "generated", "cached", "total_s")})


def compare(first, second):
    files, a = collect(first, WAVES[0])
    other, b = collect(second, WAVES[1])
    require(files == other, "mixed_revisions")
    previous, failed = feedback.notes(files, confirm=True)
    require(list(a) == list(b) == list(failed), "project_coverage")
    # Only read_run validated names reach here. Each batch has a unique start time.
    times = [int(s.partition("-")[2].split(".")[0]) for s in [*files, *first, *second]]
    require(times == sorted(set(times)), "project_sequence")
    originals = [s for name in files for s in read_run(name)[1]]
    spending = {"initial": cost(originals)}
    groups = {policy: {k: (a if assignment(k, WAVES[0])[0] == policy else b)[k]
                       for k in failed} for policy in POLICIES}
    spending.update({p: cost(items.values()) for p, items in groups.items()})
    tests = feedback.source_tests(confirm=True)
    reports = {}
    for policy, items in groups.items():
        updates = {k: v["result"]["prediction"] for k, v in items.items()}
        grade = polyglot.grade({**previous, **updates}, feedback=True, confirm=True)
        report = feedback.validate(grade["results"], tests, confirm=True)
        require(set(report) <= set(failed), "original_grade_changed")
        reports[policy] = report
    scores = differences(failed, reports, tests)
    return dict(pilot=True, tasks=len(previous), initial_solved=len(previous) - len(failed),
                retries_per_policy=len(failed), cost=spending,
                **scores)


def differences(failed, reports, tests):
    results = []
    for ix, key in enumerate(polyglot.PROJECTS):
        if key not in failed:
            continue
        ordered = list(feedback.methods(key, tests[key], confirm=True))
        names = set(ordered)
        shown = set(ordered[ix % 2::2])
        before, after = (feedback.missed(key, reports[p], names) for p in POLICIES)
        results.append(dict(key=key, prior=before == set(), redraft=after == set(),
                            visible=feedback.split_metrics(shown, before, after, "prior"),
                            unshown=feedback.split_metrics(names - shown, before, after, "prior")))
    gains = sum(r["redraft"] and not r["prior"] for r in results)
    losses = sum(r["prior"] and not r["redraft"] for r in results)
    known = [r["unshown"] for r in results if r["unshown"] is not None]
    complete = len(known) == len(results)
    net = sum(m["gains"] - m["losses"] for m in known)
    solved = {p: len(polyglot.PROJECTS) - len(reports[p]) for p in POLICIES}
    return dict(solved=solved, gains=gains, losses=losses, splits_complete=complete,
                unshown_net=net if complete else None,
                confirmed=complete and gains > 0 and losses == 0 and net > 0, results=results)
