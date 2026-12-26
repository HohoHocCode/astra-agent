"""Eighteen controlled failures on development data and short-lived workspaces."""
from unittest.mock import patch

from . import generalization_registry as registry
from .evidence import Catalog
from .generalization_audit import Audit
from .generalization_decision import evaluate
from .generalization_fixture import DEV, sample
from .generalization_history import bind, observation, prepare
from .generalization_worker import validate
from .memory_schema import digest
from .protocol import AstraError, require
from .relevance import Search
from .repository_index import RepositoryIndex
from .sandbox_grader import attribution
from .sandbox_transport import _match
from .sandbox_workspace import Sandbox


def _reject(events, group, name, code, action):
    try:
        action()
    except AstraError as error:
        require(error.code == code, "unexpected_generalization_failure")
    else:
        raise AstraError("missed_generalization_fault")
    events.append({"id": f"G{len(events)+1:02}", "group": group, "test": name,
                   "code": code, "passed": True})


def _splits(events):
    _reject(events, "split", "partial_development", "invalid_generalization_keys",
            lambda: registry.split_guard(DEV[:-1]))
    with patch.object(registry, "CHECK", DEV):
        _reject(events, "split", "overlapping_splits", "invalid_generalization_split",
                lambda: registry.split_guard(DEV))

    def repeated(key):
        return sample(DEV[0] if key == DEV[1] else key)

    with patch.object(registry, "sample", side_effect=repeated):
        _reject(events, "split", "duplicate_origin", "duplicate_fixture_origin",
                lambda: registry.inputs(DEV))


def _histories(events, data, stored):
    episode, stamp, report, ms = stored
    _reject(events, "history", "different_project", "learning_origin_mismatch",
            lambda: bind(dict(data, project="unrelated"), episode))
    files = dict(data["files"])
    files[next(iter(files))] += "\n# changed snapshot\n"
    _reject(events, "history", "changed_snapshot", "learning_origin_mismatch",
            lambda: bind(dict(data, files=files), episode))
    altered = (dict(episode, calls=episode["calls"] + 1), stamp, report, ms)
    _reject(events, "history", "modified_episode", "altered_learning_episode",
            lambda: observation(data, altered, "learned", 0, "hybrid"))


def _leakage(events, data, stored):
    def annotated(key):
        return dict(sample(key), expected="completed")

    with patch.object(registry, "sample", side_effect=annotated):
        _reject(events, "leakage", "annotated_project", "unexpected_fixture_field",
                lambda: registry.inputs(DEV))
    empty = observation(data, stored, "controlled", 0, "stateless")
    learned = observation(data, stored, "learned", 0, "hybrid")
    validate(empty, "stateless")
    validate(learned, "hybrid")
    _reject(events, "leakage", "key_in_packet", "invalid_worker_fields",
            lambda: validate(dict(empty, key=DEV[0]), "stateless"))
    _reject(events, "leakage", "path_in_packet", "invalid_worker_fields",
            lambda: validate(dict(learned, answer=["oracle"]), "hybrid"))


def _pairs(events, data, stored, audit, raw):
    packet = observation(data, stored, "learned", 0, "hybrid")
    response = [[digest(packet, 12, "index"), raw, None]]
    _reject(events, "pairing", "wrong_arm", "trial_identity_mismatch",
            lambda: _match(response, [(packet, 12, "hybrid")]))
    actual = dict(key=DEV[0], arm="hybrid", applied=True, cap=12, order=0)
    masked = dict(actual, applied=False, order=1)
    _reject(events, "pairing", "wrong_mask_order", "unmatched_control",
            lambda: attribution(actual, masked))
    applied = dict(raw, applied=True, retrieved=True)
    _reject(events, "pairing", "missing_mask", "missing_matched_control",
            lambda: audit.add(DEV[0], 12, 0, "hybrid", "learned", applied, None))


def _measurements(events, data, audit, raw):
    _reject(events, "measurement", "empty_grid", "incomplete_trial", lambda: evaluate([], DEV))
    # Reuse one real trace as a synthetic matched set. Only the retrieval flag differs.
    for order in (0, 1):
        for arm in registry.ARMS:
            changed = dict(raw, retrieved=arm == "candidate" and order == 1)
            audit.add(DEV[0], 12, order, arm, "learned", changed, None)
    _reject(events, "measurement", "duplicate_cell", "duplicate_trial_cell",
            lambda: audit.add(DEV[0], 12, 0, "stateless", "learned", raw, None))
    catalog = Catalog(Search(RepositoryIndex(data["files"])))
    _reject(events, "measurement", "retrieval_disagreement", "inconsistent_signal",
            lambda: audit._pair("learned", DEV[0], 12, catalog))


def _box():
    return Sandbox({"worker.py": b"baseline"}, {"arm.py": b"policy"}, {"oracle.json": b"{}"})


def _clean(box):
    require(box.rollback_verified and box.cleanup_verified and not box.root.exists(),
            "generalization_cleanup_failed")


def _recovery(events):
    box = _box()

    def interrupt():
        with box:
            box.verify()
            raise AstraError("injected_interruption")

    _reject(events, "recovery", "interrupted_run", "injected_interruption", interrupt)
    _clean(box)
    with _box() as box:
        with patch.object(box, "_remove", side_effect=PermissionError()):
            _reject(events, "recovery", "blocked_rollback", "sandbox_rollback", box.rollback)
        require(not box.rollback_verified and box.resume(), "generalization_resume_failed")
        _clean(box)
    with _box() as box:
        box.rollback()
        remove = box._remove

        def partial(path):
            remove(path)
            raise PermissionError()

        with patch.object(box, "_remove", side_effect=partial):
            _reject(events, "recovery", "partial_cleanup", "sandbox_cleanup", box.cleanup)
        require(not box.cleanup_verified and box.resume(), "generalization_resume_failed")
        _clean(box)


def drills():
    """Fail closed on the first missing rejection, unexpected code or incomplete cleanup."""
    events = []
    _splits(events)
    data = sample(DEV[0])
    items = {DEV[0]: data}
    with _box() as box:
        stored = prepare(items, box.state)[DEV[0]]
        _histories(events, data, stored)
        _leakage(events, data, stored)
        audit = Audit(items)
        raw = dict(report=stored[2], ms=stored[3], applied=False, retrieved=False, scanned=0,
                   index_checks=0, restore_ms=0.0, signal_ms=0.0)
        _pairs(events, data, stored, audit, raw)
        _measurements(events, data, audit, raw)
        box.verify()
    _clean(box)
    _recovery(events)
    require(len(events) == 18, "incomplete_generalization_drills")
    return {"passed": len(events), "drills": events, "cleanup_verified": True,
            "rollback_verified": True}
