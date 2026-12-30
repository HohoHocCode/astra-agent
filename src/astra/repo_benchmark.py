"""Offline navigation comparisons. Score only after all rankings for a question exist."""
from __future__ import annotations

from collections import Counter
import json
from time import perf_counter

from .protocol import AstraError, require
from .repo_evidence import packet, verify
from .repo_tasks import tasks
from .retrieval_router import ARMS, Router


def measure(index, query, arm, profile, observation, *, project=None, text_sink=None):
    """Separate instances pay for native ranking. External work is charged on each use."""
    class Replay:
        def observe(self, request):
            require(request == query, "observation_mismatch")
            return observation

    start = perf_counter()
    router = Router(index, query, Replay() if observation else None)
    result = router.select(arm)
    context = router.context(arm, profile)
    verify(index, context, result)
    elapsed = (perf_counter() - start) * 1000
    ext = result.external
    # A native fallback is useful for the user but gives no external credit.
    fallback = bool(ext and result.used == "graph")
    extra = {}
    if text_sink is not None:
        # Exclude capture overhead from timed retrieval. Reuse the cached observation.
        raw = json.dumps(packet(project, router, arm, profile), ensure_ascii=False,
                         separators=(",", ":"))
        size = len(raw.encode()) + 1
        extra = dict(packet_bytes=size, prompt_fits=size <= 12 * 1024)
        text_sink[arm] = raw + "\n"
    return dict(arm=arm, actual=result.used, fallback=fallback, reason=result.reason,
                paths=[h.path for h in result.hits[:5]],
                spans=[(r["path"], s["start"], s["end"]) for r in context["evidence"]
                       for s in r["snippets"]],
                files=len(context["evidence"]), evidence_bytes=context["bytes"],
                retrieval_ms=round(elapsed, 4), calls=ext.calls if ext else 0,
                provider_ms=ext.elapsed_ms if ext else 0, peak_mib=ext.peak_mib if ext else 0, **extra)


def grade(task, row):
    required = {p for p, _, _ in task.anchors}
    spans = row.pop("spans")
    complete = all(any(p == path and a <= n <= b for path, a, b in spans)
                   for p, n, _ in task.anchors)
    hits = {f"hits_{k}": len(required & set(row["paths"][:k])) for k in (1, 3, 5)}
    return dict(key=task.key, group=task.group, **row, complete=complete,
                credit=complete and not row["fallback"], relevant=len(required), **hits)


def summarize(rows):
    require(rows and len({r["key"] for r in rows}) == len(rows), "unpaired_trials")
    active = [r for r in rows if not r["fallback"]]
    total = sum(r["relevant"] for r in rows)
    recall = {f"recall_at_{k}": round(sum(r[f"hits_{k}"] for r in active) / total, 4)
              for k in (1, 3, 5)}
    hit_rate = {f"hit_at_{k}": round(sum(r[f"hits_{k}"] > 0 for r in active) / len(rows), 4)
                for k in (1, 3, 5)}
    totals = {k: round(sum(r[k] for r in rows), 3)
              for k in ("evidence_bytes", "files", "calls", "provider_ms", "retrieval_ms")}
    return dict(tasks=len(rows), evidence_complete=sum(r["credit"] for r in rows),
                delivered_including_fallback=sum(r["complete"] for r in rows),
                fallbacks=dict(Counter(r["reason"] for r in rows if r["fallback"])),
                direct=sum(r["reason"] == "direct" for r in rows),
                peak_mib=max(r["peak_mib"] for r in rows),
                attributed_ms=round(totals["retrieval_ms"] + totals["provider_ms"], 3),
                **recall, **hit_rate, **totals)


def compare(rows, arms):
    require(list(rows) == list(arms) and arms[0] == "graph", "unpaired_trials")
    output = {}
    keys = [item["key"] for item in rows["graph"]]
    control = {item["key"] for item in rows["graph"] if item["credit"]}
    for arm, samples in rows.items():
        require([item["key"] for item in samples] == keys and
                all(item["arm"] == arm for item in samples), "unpaired_trials")
        summary = summarize(samples)
        solved = {item["key"] for item in samples if item["credit"]}
        gains, losses = sorted(solved - control), sorted(control - solved)
        output[arm] = dict(**summary, gains=gains, losses=losses,
                           repeat_for_quality=bool(gains and not losses and not summary["fallbacks"]),
                           tokens_measured=False, adopted=False)
    return output


def evaluate(project, split, *, provider=None, profile="micro", detail=False, samples=None):
    require(split in ("dev", "check"), "unknown_split")
    project.check()
    index = project.index
    arms = ARMS if provider is not None else ARMS[:2]
    by_arm = {a: [] for a in arms}
    missing = []
    cohort = [t for t in tasks(project.name) if t.split == split]
    for task in cohort:
        for path, n, anchor in task.anchors:
            if path in index.files:
                require(anchor in index.lines(path, n, n), "invalid_anchor")
            else:
                require(path in project.excluded, "missing_evidence")
        if any(p in project.excluded for p, _, _ in task.anchors):
            missing.append(task.key)
            continue
        observation = provider.observe(task.query) if provider is not None else None
        if observation:
            observation.validate(index, task.query)
            if observation.reason in ("memory_pressure", "provider_network",
                    "projection_changed", "provider_cleanup", "provider_timeout", "cpu_busy",
                    "memory_busy", "storage_low", "provider_version"):
                raise AstraError("batch_interrupted_" + observation.reason)
        texts = {} if samples is not None else None
        measurements = [measure(index, task.query, a, profile, observation,
                                project=project, text_sink=texts) for a in arms]
        if samples is not None:
            samples.update({arm + "." + task.key: value for arm, value in texts.items()})
        for row in measurements:
            by_arm[row["arm"]].append(grade(task, row))
    project.check()
    return dict(schema="astra.repo-pilot.v1", source=project.identity(), split=split,
                registered=len(cohort), unavailable=missing, profile=profile, model=False,
                shared_observations=provider is not None, results=compare(by_arm, arms),
                **({"details": by_arm} if detail else {}))
