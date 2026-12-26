"""Host-only oracle and integrity checks for cold G trials."""
import ast
from collections import defaultdict
from math import isfinite

from .evidence import Catalog
from .memory_schema import digest
from .plan_schema import READS
from .protocol import require
from .recovery_diagnosis import describe
from .recovery_transfer_fixture import sample
from .recovery_transfer_labels import label
from .relevance import Search
from .repository_index import RepositoryIndex
from .sandbox_grader import grade_input
from .task_understanding import matches, understand


def catalog_for(data):
    return Catalog(Search(RepositoryIndex(data["files"])))


def paths(catalog, goal):
    """All simple paths in the registered forward grammar, independent of ranking."""
    require(goal.intent == "trace_execution" and len(goal.anchors) == 2, "bad_transfer_goal")
    start, endpoint = goal.anchors
    todo = [[r] for r in catalog.rows if matches(r, start)]
    while todo:
        path = todo.pop()
        if len(path) > 1 and matches(path[-1], endpoint):
            yield path
        elif len(path) < 4:
            todo.extend(path + [r] for r in catalog.forward[path[-1]] - set(path))


def audit_label(data, expected):
    status, accepted = expected
    goal = understand(data["query"])
    catalog = catalog_for(data)
    if goal.intent == "unsafe":
        require(status == "unsafe_task" and accepted == [], "bad_transfer_refusal")
    else:
        found = sorted(paths(catalog, goal))
        require(sorted(accepted) == found and status == (
            "completed" if found else "insufficient_evidence"), "bad_transfer_paths")
    return catalog


def audit(keys):
    """Reject exact reuse. Report coarse shape collisions without removing hard cases."""
    projects, snapshots, bodies, routes = set(), set(), set(), set()
    shapes = defaultdict(list)
    total = 0
    for key in keys:
        data, expected = sample(key), label(key)
        require(set(data) == {"files", "project", "query"}, "transfer_metadata")
        catalog = audit_label(data, expected)
        source = digest(sorted(data["files"].values()))
        project = data["project"]
        require(project not in projects and source not in bodies
                and catalog.index.digest not in snapshots, "duplicate_transfer_source")
        snapshots.add(catalog.index.digest)
        projects.add(project)
        bodies.add(source)
        syntax = sorted(tuple(type(n).__name__ for n in ast.walk(ast.parse(code)))
                        for code in data["files"].values())
        degrees = sorted((len(catalog.backward[r]), len(catalog.forward[r])) for r in catalog.rows)
        shapes[digest(syntax, degrees)].append(key)
        for path in expected[1]:
            require(tuple(path) not in routes, "duplicate_transfer_path")
            routes.add(tuple(path))
            total += 1
    return dict(projects=len(projects), snapshots=len(snapshots), paths=total,
                structures=len(shapes), similar=[ids for ids in shapes.values() if len(ids) > 1])


def _probe(arm, data, decisions):
    probes = [d for d in decisions if "scanned" in d]
    eligible = next((d for d in decisions if d["eligible"]), None)
    expected = [eligible] if eligible and arm in ("index", "r01") else []
    require(probes == expected, "transfer_probe_count")
    signal = None
    for d in decisions:
        require(type(d["decision_ms"]) in (float, int) and isfinite(d["decision_ms"])
                and d["decision_ms"] >= 0 and d["changed"] == (d["chosen"] != d["default"]),
                "bad_transfer_decision")
        edges = None
        if "scanned" in d:
            catalog = catalog_for(data)
            target = understand(data["query"]).anchors[-1]
            names = [ref for ref in catalog.rows if matches(ref, target)]
            require(d["scanned"] == len(catalog.rows) and len(d["points"]) >= 2,
                    "bad_transfer_scan")
            choices = [d["points"][i]["next"] for i in (0, -1)]
            if len(names) == 1:
                edges = [(ref, names[0]) in catalog.edges for ref in choices]
            signal = (d["failed_step"], choices, len(names), d["scanned"], edges)
        require(d["edges"] == edges and d["checks"] == (2 if edges is not None else 0),
                "bad_transfer_edges")
        if arm in ("adaptive", "index", "r01"):
            switch = arm == "r01" and edges == [True, False]
            require(d["changed"] == switch and (not switch or
                    (d["chosen"] == d["points"][0]["step"] and d["revised"])),
                    "bad_transfer_switch")
    return signal


def grade(key, cap, order, arm, data, raw):
    require(data == dict(sample(key), order=order) and raw["parity"] is
            (arm == "adaptive" and order == 0), "bad_transfer_identity")
    report, diag, decisions = raw["report"], raw["diagnosis"], raw["decisions"]
    reason = diag["failure_reason"]
    require(describe(report, reason.lower() if reason else None, decisions) == diag,
            "bad_transfer_diagnosis")
    actual = [change for change in report["changes"] if change["reason"] == "insufficient_evidence"]
    revised = [d for d in decisions if d["revised"]]
    require(len(actual) == len(revised) and all(d["chosen"] in change["replaced"]
            for d, change in zip(revised, actual)) and not raw["applied"]
            and raw["index_checks"] == sum(d["checks"] for d in decisions), "bad_transfer_trace")
    signal = _probe(arm, data, decisions)
    expected = label(key)
    row = grade_input(key, cap, order, arm, raw, data, expected)
    del row["helpful"], row["applied"]
    row.update(reason=reason, signature=digest(report), context_bytes=raw["context_bytes"],
               evidence_bytes=report["evidence_bytes"])
    reads = {obs["step"]: obs["arguments"]["ref"] for obs in report["observations"]
             if obs["action"] in READS and obs["status"] == "ok"}
    info = dict(choices=[d["chosen"] for d in decisions if d["revised"]],
                scanned=sum(d.get("scanned", 0) for d in decisions),
                dead=bool(diag["dead_ends"]), opportunity=bool(diag["opportunities"]),
                eligible=any(d["eligible"] for d in decisions),
                changed=any(d["changed"] and d["revised"] for d in decisions),
                signal=signal, retained=report["reused"], discarded=report["discarded"],
                peak=report["peak_request_bytes"], reads=len(reads), retries=sum(
                    e["state"] == "RUNNING" and e["action"] in READS and e["attempt"] > 1
                    for e in report["events"]), decisions=digest([
                        {k: v for k, v in d.items() if k != "decision_ms"} for d in decisions]))
    if arm == "r01":
        from .recovery_transfer_failures import indicators
        info.update(indicators(decisions, reads, expected[1], signal))
    return row, info
