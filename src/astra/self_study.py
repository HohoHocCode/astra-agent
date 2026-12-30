"""A single diagnosis and at most one revision, never an automatic source edit."""
from __future__ import annotations

import difflib
from hashlib import sha256
from pathlib import Path

from .ledgers import read_run
from .project_check import cost
from .protocol import Message, Request, encode, parse_object, require
from .public_inputs import CACHE
from .public_pilot import Prompt, prediction
from .self_grade import KEEP, canonical, controls, evaluate, negative_controls, summarize, version
from .self_tasks import TASKS, snapshots

INSTRUCTION = (
    "Audit one Python function. If it already meets the contract, reply with exactly KEEP. "
    "Otherwise return only one corrected def with the identical signature. You may describe "
    "the defect in one # comment. No markdown, imports, decorators, tools or extra definitions. "
    "Only the named helpers and ordinary builtins are available. Do not access files or services."
)


def fingerprint(obj):
    return sha256(encode(obj)).hexdigest()


def initial(key, starter):
    spec = TASKS[key]
    text = (spec.contract + "\nExamples as [input, expected] pairs:\n" + canonical(spec.visible)
            + "\nCurrent function:\n" + starter)
    return Request((Message("system", INSTRUCTION), Message("user", text)), max_tokens=1024)


def revise(request, previous, missed):
    note = ("Check the contract against the examples. Your submission did not pass example "
            "number(s) " + ", ".join(map(str, missed)) +
            ". Reply with one corrected def, or KEEP to retain the original function.")
    return Request(request.messages + (Message("assistant", previous or "# No complete answer."),
                                      Message("user", note)), max_tokens=request.max_tokens)


def saved(name, data=None):
    """Write-once, content-addressed local artifacts. Never accept a user-provided path."""
    require(len(name) == 64 and all(x in "0123456789abcdef" for x in name), "study_key")
    path = CACHE / ("self-" + name + ".json")
    require(path.resolve() == path, "study_path")
    if data is not None and not path.exists():
        payload = encode(data)
        require(len(payload) <= 1 << 20, "study_size")
        with path.open("xb") as f:
            f.write(payload)
    require(path.is_file() and path.stat().st_size <= 1 << 20, "missing_study_record")
    frozen = parse_object(path.read_bytes())
    require(data is None or data == frozen, "study_changed")
    return frozen


def verify_controls():
    proof = controls()
    proof["negative_controls"] = negative_controls()
    return saved(fingerprint(["controls", version()]), proof)


def ready():
    proof = saved(fingerprint(["controls", version()]))
    require(proof == dict(study=version(), tasks=len(TASKS), reference_checks=36,
                          starter_checks=20, starter_solved=1, negative_controls=3), "study_controls")
    return proof


def read_samples(files, requests, originals):
    require(0 < len(files) <= len(requests), "function_ledgers")
    stamp = version()
    samples = {}
    for name in files:
        require(type(name) is str and name.startswith("improve-"), "function_ledger")
        for row in read_run(name)[1]:
            key, info = row["case"], row["result"]
            require(key in requests and key not in samples and len(row["rows"]) == 1
                    and info.get("ok") is True and info.get("reason") == "ungraded"
                    and info.get("study") == stamp and info.get("originals") == originals
                    and info.get("request") == fingerprint(requests[key].wire(True))
                    and type(info.get("prediction")) is str
                    and len(info["prediction"].encode()) <= 16384, "function_record")
            samples[key] = row
    require(list(samples) == list(requests), "function_coverage")
    return {k: s["result"]["prediction"] for k, s in samples.items()}, cost(samples.values())


def start():
    ready()
    return {key: initial(key, pair[1]) for key, pair in snapshots().items()}


def freeze(files, *, create=False):
    requests = start()
    previous, spend = read_samples(files, requests, [])
    token = fingerprint(["visible", version(), files, previous])
    record = saved(token, evaluate(previous) if create else None)
    require(list(record) == list(TASKS), "function_coverage")
    revisions = {}
    for k, row in record.items():
        bits = row["bits"]
        require(len(bits) == len(TASKS[k].visible) and set(bits) <= set("01"), "visible_checks")
        missed = [j for j, b in enumerate(bits, 1) if b == "0"]
        if missed:
            revisions[k] = revise(requests[k], previous[k], missed)
    return previous, record, revisions, spend


def prepare(files):
    _, report, retries, spend = freeze(files, create=True)
    return dict(tasks=len(report), revision_keys=list(retries), cost=spend)


def prompts(files, selected):
    choices = freeze(files)[2] if files else start()
    keys = list(choices) if selected is None else selected
    require(keys and keys == [k for k in choices if k in keys], "function_scope")
    result = [Prompt(k, choices[k]) for k in keys]
    require(all(len(encode(p.request.wire(True))) <= 65536 for p in result), "context_limit")
    return result


def generate(backend, items, originals, record):
    stamp = version()
    for p in items:
        reply = backend.stream(p.request, lambda _: None)
        body = prediction("improve", reply)
        if len(body.encode()) > 16384:
            body = ""
        record(p.key, dict(ok=True, reason="ungraded", study=stamp, originals=originals,
                           request=fingerprint(p.request.wire(True)), prediction=body))


def delta(starter, choice, label):
    if choice in ("", KEEP):
        return ""
    return "".join(difflib.unified_diff(starter.splitlines(keepends=True),
                   (choice.rstrip() + "\n").splitlines(keepends=True),
                   fromfile="snapshot/" + label, tofile="proposal/" + label))


def revision_changes(first, revised):
    """A retry can lose a previously fixed check even on a partially solved function."""
    changes = {}
    for key, item in revised.items():
        pairs = list(zip(first[key]["bits"], item["bits"], strict=True))
        cut = len(TASKS[key].visible)
        changes[key] = {name: dict(gained=group.count(("0", "1")), lost=group.count(("1", "0")))
                        for name, group in (("visible", pairs[:cut]), ("hidden", pairs[cut:]))}
    return changes


def score(files, retry):
    previous, dev, requests, initial_cost = freeze(files)
    require(bool(retry) == bool(requests), "function_coverage")
    proposals, retry_cost = read_samples(retry, requests, files) if retry else ({}, cost([]))
    stamps = [int(s.partition("-")[2].split(".")[0]) for s in [*files, *retry]]
    require(stamps == sorted(set(stamps)), "function_sequence")
    # Freeze both sets of submissions before touching any undisclosed checks.
    original = snapshots()
    first = evaluate(previous, hidden=True)
    require(all(first[k]["bits"].startswith(dev[k]["bits"]) for k in first), "visible_changed")
    revised = evaluate(proposals, hidden=True) if proposals else {}
    final = {**previous, **proposals}
    before, after = summarize(previous, first), summarize(final, {**first, **revised})
    rescued = [a["key"] for a, b in zip(before["results"], after["results"], strict=True)
               if b["solved"] and not a["solved"]]
    lost = [a["key"] for a, b in zip(before["results"], after["results"], strict=True)
            if a["solved"] and not b["solved"]]
    changes = revision_changes(first, revised)
    lost_checks = sum(part["lost"] for row in changes.values() for part in row.values())
    after["eligible"] = after["eligible"] and not lost and lost_checks == 0
    require(original == snapshots(), "snapshot_changed")
    results = dict(study=version(), pilot=True, initial=before, final=after, recovered=rescued,
                   lost=lost, revision_changes=changes, retry_losses=lost_checks,
                   cost=dict(initial=initial_cost, retry=retry_cost),
                   eligible=after["eligible"], applied=False)
    key = fingerprint(["report", version(), files, retry, previous, proposals])
    changes = {k: delta(original[k][1], value, TASKS[k].name + ".py") for k, value in final.items()}
    saved(key, dict(ledgers=[*files, *retry], results=results, diffs=changes))
    return dict(results, local_report="self-" + key + ".json")
