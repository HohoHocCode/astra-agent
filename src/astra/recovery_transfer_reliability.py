"""Local G fault injections using Dev inputs and disposable workspaces only."""
from collections import Counter
from copy import deepcopy
from unittest.mock import patch

from . import recovery_transfer_registry as registry
from .protocol import require
from .recovery_decision import _grid
from .recovery_reliability import _event, _reject, _workspace
from .recovery_transfer_coverage import ratio
from .recovery_transfer_fixture import sample
from .recovery_transfer_grader import grade
from .recovery_transfer_labels import label
from .recovery_worker import _batch, _trial
from .sandbox_grader import grade_input
from .sandbox_transport import _match

_COUNTS = dict(leakage=4, baseline=3, pairing=4, evidence=4, metrics=3, order=3, workspace=3)
_KEY = "G01"


def _leakage(events, data):
    for name, value in (("key", _KEY), ("split", "dev"), ("family", "direct"),
                        ("label", label(_KEY))):
        changed = {**data, name: value}
        _reject(events, "leakage", name, "invalid_recovery_request",
                lambda: _trial(changed, 6, "adaptive"))


def _baseline(events):
    # Check the actual sources first. Each fault changes just one in-memory read.
    original = registry.frozen()
    for name in ("recovery_controller", "recovery_worker", "recovery_strategies"):
        altered = {**original, name: original[name] + b" "}
        with patch.object(registry, "_load", altered.__getitem__):
            _reject(events, "baseline", name, "recovery_transfer_baseline_changed",
                    registry.frozen)


def _pairing(events, data, packet):
    files = dict(data["files"])
    files[next(iter(files))] += "\n"
    for name, job in (
            ("project_identity", (dict(data, project="other"), 6, "adaptive")),
            ("source_bytes", (dict(data, files=files), 6, "adaptive")),
            ("call_cap", (data, 12, "adaptive")),
            ("arm_identity", (data, 6, "r01"))):
        _reject(events, "pairing", name, "trial_identity_mismatch",
                lambda: _match(packet, [job]))


def _evidence(events, data, raw):
    expected = label(_KEY)
    for name, code, change in (
            ("stale_snapshot", "invalid_citation",
             lambda r: r["evidence"][0].update(snapshot="0" * 64)),
            ("unread_step", "unread_evidence", lambda r: r["evidence"][0].update(step="T00")),
            ("missing_definition", "missing_live_read", lambda r: r["evidence"].pop()),
            ("wrong_call_site", "invalid_trial_proof", lambda r: r["links"][0].update(line=0))):
        trial = deepcopy(raw)
        change(trial["report"])
        _reject(events, "evidence", name, code,
                lambda: grade_input(_KEY, 6, 0, "adaptive", trial, data, expected))


def _rows(row):
    """Build a one-project validation grid. These copies are never scored as runs."""
    rows = [dict(row, arm=arm, cap=cap, order=order)
            for cap in registry.CAPS for arm in registry.ARMS for order in (0, 1)]
    _grid(rows, (_KEY,))
    return rows


def _metrics(events, rows):
    _reject(events, "metrics", "missing_cell", "incomplete_recovery_grid",
            lambda: _grid(rows[:-1], (_KEY,)))
    _reject(events, "metrics", "duplicate_cell", "duplicate_recovery_cell",
            lambda: _grid([*rows[:-1], rows[0]], (_KEY,)))
    _reject(events, "metrics", "numerator_exceeds_denominator", "bad_transfer_ratio",
            lambda: ratio(2, 1))


def _orders(events, rows):
    for field, value in (("signature", "changed"), ("calls", 3), ("index_checks", 2)):
        altered = [dict(row, **{field: value}) if (row["order"], row["arm"], row["cap"])
                   == (1, "index", 6) else row for row in rows]
        _reject(events, "order", field, "recovery_order_mismatch",
                lambda: _grid(altered, (_KEY,)))


def _interruptions(events):
    expected = dict(status="clean", remaining_files=0, remaining_directories=0,
                    rollback_verified=True, cleanup_verified=True)
    for phase in ("active", "rolling_back", "cleaning"):
        record = _workspace(phase)
        require(record == expected, "transfer_cleanup_failed")
        _event(events, "workspace", phase, record["status"])


def reliability():
    """Return a report only when all expected guards and workspace checks passed."""
    events = []
    _baseline(events)
    data = dict(sample(_KEY), order=0)
    jobs = [(data, 6, "adaptive")]
    packet = _batch(dict(jobs=jobs, policy=None))
    (raw, mask), = _match(packet, jobs)
    row, _ = grade(_KEY, 6, 0, "adaptive", data, raw)
    require(mask is None and row["correct"] and row["calls"] == 4
            and row["index_checks"] == 0, "transfer_drill_setup")
    _leakage(events, data)
    _pairing(events, data, packet)
    _evidence(events, data, raw)
    rows = _rows(row)
    _metrics(events, rows)
    _orders(events, rows)
    _interruptions(events)
    require(Counter(e["group"] for e in events) == _COUNTS
            and len({e["name"] for e in events}) == len(events) == 24
            and all(e["passed"] is True for e in events), "incomplete_transfer_drills")
    return dict(drills=len(events), passed=len(events), cases=events, verified=True,
                cleanup_verified=True, rollback_verified=True)
