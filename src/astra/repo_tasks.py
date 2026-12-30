"""Frozen questions and source-line oracles. These never enter provider requests."""
from __future__ import annotations

from dataclasses import dataclass

from .protocol import require
from .repo_samples import DOMAINS


@dataclass(frozen=True)
class Task:
    key: str
    split: str
    group: str
    query: str
    # A complete result must contain each anchor and cite its exact line.
    anchors: tuple[tuple[str, int, str], ...]


def synthetic():
    for n, (area, item) in enumerate(DOMAINS):
        root = "src/" + area + "/"
        rules = (root + "rules.py", 1, "validate_" + item)
        intake = (root + "intake.py", 4, "validate_" + item)
        calendar = (root + "calendar.py", 4, "accept_" + item)
        receipt = (root + "receipt.py", 5, "schedule_" + item)
        test = ("tests/test_" + area + ".py", 4, "schedule_" + item)
        questions = (
            ("definition", f"Locate the definition of validate_{item}.", (rules,)),
            ("caller", f"Which function calls validate_{item} directly?", (intake,)),
            ("dependency", f"Trace schedule_{item} back through intake to the validation rule.",
             (calendar, intake, rules)),
            ("impact", f"Which production code and regression test call schedule_{item}?",
             (receipt, test)),
            ("test", f"Find the test for rejecting zero units in the {area} schedule.", (test,)),
            ("ambiguous", f"Which label definition adds the {area} prefix, ignoring old archives?",
             ((root + "rules.py", 4, "def label"),)),
        )
        for i, (group, query, anchors) in enumerate(questions, 1):
            yield Task(f"S{n + 1}{i}", "dev" if n < 2 else "check", group, query, anchors)


B = {"P": "src/blinker/__init__.py", "B": "src/blinker/base.py",
     "U": "src/blinker/_utilities.py", "C": "tests/test_context.py",
     "S": "tests/test_signals.py", "Y": "tests/test_symbol.py"}
H = {"P": "src/pyproject_hooks/__init__.py", "I": "src/pyproject_hooks/_impl.py",
     "R": "src/pyproject_hooks/_in_process/__init__.py",
     "H": "src/pyproject_hooks/_in_process/_in_process.py", "T": "tests/test_call_hooks.py",
     "F": "tests/test_hook_fallbacks.py", "N": "tests/test_inplace_hooks.py",
     "A": "tests/samples/path-pollution/setup.py",
     "M": "tests/samples/pkg_intree_metadata/backend/intree_backend.py",
     "D": "tests/samples/buildsys_pkgs/buildsys.py"}

# Line numbers refer to the pinned release, never to an edited copy.
BLINKER = (
    ("Where are Namespace and default_namespace exposed to package users?",
     "P:10:__all__ P:4:default_namespace"),
    ("Find the mute context manager and the regression test for a suppressed send.",
     "B:192:muted S:466:test_mute_signal"),
    ("Where is a bound method converted to a weak reference instead of an ordinary ref?",
     "U:60:make_ref U:62:WeakMethod"),
    ("Which test exercises a temporary receiver limited to one sender?",
     "C:27:test_temp_connection_for_sender"),
    ("Find the code and test that preserve Symbol identity after a pickle round trip.",
     "U:38:__getnewargs__ U:24:__new__ Y:21:test_pickled_symbols"),
    ("Where is a callback registered both globally and for a particular sender deduplicated, "
     "and which test covers it?", "B:326:receivers_for B:343:ANY_ID S:397:test_no_double_send"),
    ("CI note: unrelated timeout in email worker. Which test checks temporary subscription "
     "cleanup even on a BaseException, and where is the cleanup implemented?",
     "C:52:test_temp_connection_failure B:168:connected_to B:189:disconnect"),
    ("Which helper gives separately constructed equal integers the same sender key, "
     "and what test demonstrates it?", "U:42:make_id S:488:test_int_sender"),
    ("Where does asynchronous dispatch adapt an ordinary callback and which test mixes "
     "both kinds of receivers?", "B:255:send_async B:297:_sync_wrapper S:260:test_async_receiver"),
    ("Which routine prunes empty sender and receiver buckets after disconnects and what test "
     "checks the bucket counts?", "B:430:_cleanup_bookkeeping S:161:test_empty_bucket_growth"),
)
HOOKS = (
    ("Where does the package preserve the deprecated BackendInvalid exception alias?",
     "P:26:BackendInvalid P:26:BackendUnavailable"),
    ("Which helper locates the bundled subprocess script on Python 3.8 and later Python versions?",
     "R:13:_in_proc_script_path R:19:resources.as_file"),
    ("Find where a temporary subprocess runner is restored on error and the test for that behavior.",
     "I:159:subprocess_runner T:151:test_runner_replaced_on_exception"),
    ("Which sample backend supplies wheelwright and editables together and which test checks "
     "the editable requirements?", "D:17:get_requires_for_build_editable T:51:test_get_requires_for_build_editable"),
    ("Where is a wheel produced during metadata preparation considered for reuse and how are "
     "multiple candidate wheels handled?", "H:245:_find_already_built_wheel H:250:WHEEL_BUILT_MARKER"),
    ("When the editable metadata fallback cannot build an editable package, where is the missing "
     "hook named and which test checks that name?",
     "H:184:prepare_metadata_for_build_editable H:202:HookMissing "
     "F:61:test_prepare_metadata_for_build_editable_missing_build_editable"),
    ("CI warning about wheel cache unrelated. Which setup script records the interpreter search "
     "path, and which test checks the helper directory is absent?",
     "A:7:captured_sys_path A:8:TEST_POLLUTION_OUTDIR T:189:test_path_pollution"),
    ("Find the in-tree sample that reads a distribution entry point and the test checking its "
     "group, name and value.", "M:4:get_requires_for_build_sdist M:6:entry_points "
     "N:92:test_intree_backend_importlib_metadata_interoperation"),
    ("Where does the child report a backend import failure in JSON and where does the parent "
     "turn it into an exception?", "H:353:main H:375:no_backend I:378:_call_hook I:402:BackendUnavailable"),
    ("Find where the caller selects the Python interpreter for a hook invocation and the test "
     "checking the first argument of the command.",
     "I:378:_call_hook I:391:python_executable T:175:test_custom_python_executable"),
)


def tasks(name):
    if name == "fixture":
        return tuple(synthetic())
    require(name in ("blinker", "hooks"), "unknown_project")
    code, aliases, rows = ("B", B, BLINKER) if name == "blinker" else ("P", H, HOOKS)
    result = []
    for i, (query, gold) in enumerate(rows):
        split = "dev" if i < 4 else "check"
        key = code + ("D" + str(i + 1) if i < 4 else "C" + str(i - 3))
        anchors = tuple((aliases[p], int(n), text)
                        for p, n, text in (s.split(":") for s in gold.split()))
        result.append(Task(key, split, "public", query, anchors))
    return tuple(result)


def validate_anchors(name, files):
    """Check the entire pinned input including any files the project index cannot accept."""
    for task in tasks(name):
        for p, n, text in task.anchors:
            require(p in files and 0 < n <= len(files[p].split("\n")) and
                    text in files[p].split("\n")[n - 1], "invalid_anchor")
