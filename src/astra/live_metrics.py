"""Measurements for completed, independently scored runs. Reject silent denominator changes."""
from __future__ import annotations

import math
import statistics

from .protocol import require


def percentile(values, q):
    """Nearest-rank quantile with explicit support size elsewhere in the report."""
    data = sorted(values)
    return data[math.ceil(len(data) * q) - 1] if data else None


def dist(values):
    xs = [v for v in values if v is not None]
    return dict(n=len(xs), p50=statistics.median(xs) if xs else None, p95=percentile(xs, .95))


def metrics(cases):
    rows = [r for c in cases for r in c["rows"]]
    answers = [r["result"]["ok"] for r in cases]
    require(all(type(v) is bool for v in answers), "invalid_score")
    ok = sum(answers)
    totals = [sum(r["total_s"] for r in c["rows"]) for c in cases]
    prefill = sum(r["prompt"] - r["cached"] for r in rows)
    output = sum(r["generated"] for r in rows)
    pp_ms = sum(r["prefill_ms"] for r in rows)
    tg_ms = sum(r["decode_ms"] for r in rows)
    offers = sum(r["offered"] for r in rows)
    prompt = sum(r["prompt"] for r in rows)
    return dict(success=ok, tasks=len(cases), requests=len(rows), prompt=prompt, generated=output,
                calls=sum(r["calls"] for r in rows), cached=prompt - prefill,
                cached_fraction=1 - prefill / prompt if prompt else None,
                prompt_tps=1000 * prefill / pp_ms if pp_ms else None,
                decode_tps=1000 * output / tg_ms if tg_ms else None,
                acceptance=sum(r["accepted"] for r in rows) / offers if offers else None,
                client_first_s=dist(r["visible_s"] for r in rows),
                engine_ttft_s=dist(r["server_ttft_s"] for r in rows),
                http_s=dist(r["wall_s"] for r in rows), task_s=dist(totals),
                total_s=sum(totals), seconds_per_success=sum(totals) / ok if ok else None)


def compare(left, right):
    """Paired screen only. Do not promote a cheaper model that loses any control success."""
    def by_id(group):
        table = {item["case"]: item for item in group}
        require(table and len(table) == len(group), "unpaired_trials")
        return table

    a, b = by_id(left), by_id(right)
    require(a.keys() == b.keys(), "unpaired_trials")
    gains = [key for key in a if b[key]["result"]["ok"] and not a[key]["result"]["ok"]]
    losses = [key for key in a if a[key]["result"]["ok"] and not b[key]["result"]["ok"]]
    baseline, candidate = metrics(left), metrics(right)
    time = baseline["total_s"]
    cost = baseline["prompt"] + baseline["generated"]
    faster = 1 - candidate["total_s"] / time if time else None
    cheaper = 1 - (candidate["prompt"] + candidate["generated"]) / cost if cost else None
    plausible = not losses and (bool(gains) or (baseline["success"] > 0 and
                               max(faster or 0, cheaper or 0) >= .10 - 1e-9))
    return dict(helpful=gains, harmful=losses, faster=faster, fewer_tokens=cheaper,
                repeat_candidate=plausible, adopted=False)
