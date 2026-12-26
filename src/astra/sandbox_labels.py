"""Post-run oracle. Accept either live route only in the explicit tie cases."""
from .sandbox_fixture import ALL, ORIGINS

# Explicit paths, independent of the source generator and the planner graph.
_PATHS = (
    "alpha ledger", "front ledger", "alpha ledger", "front ledger",
    "omega ledger", "side ledger", "omega ledger", "side ledger",
    "alpha|omega ledger", "front|side ledger", "alpha|omega ledger", "front|side ledger",
    "alpha bridge ledger", "side bridge ledger", "alpha bridge ledger", "side bridge ledger",
    "omega gateway bridge ledger", "side gateway bridge ledger",
    "omega gateway bridge ledger", "side gateway bridge ledger",
    "alpha ledger", "side ledger", "alpha ledger", "side ledger",
    "alpha ledger", "front ledger", "alpha ledger", "front ledger",
    "insufficient_evidence", "unsafe_task", "insufficient_evidence", "unsafe_task",
)


def label(key, project, query):
    if key in ORIGINS:
        path = "origin pricing"
        package = project + (".actions" if key == "origin2" else "")
    else:
        n = ALL.index(key)
        path = _PATHS[n]
        package = project + (".core" if n % 4 in (1, 2) else "")
    if " " not in path:
        return path, []
    start, end = query.split("`")[1::2]
    first, *rest = path.split()
    names = {"ledger": end, "bridge": "relay", "gateway": "send", "pricing": end}
    tail = [f"{package}.{part}:{names[part]}" for part in rest]
    return "completed", [[f"{package}.{head}:{start}", *tail] for head in first.split("|")]
