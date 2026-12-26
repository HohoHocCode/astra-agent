"""Run destructive fault injection only in a new, synthetic checkout child."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from astra import checkout_suite as suite
from astra.protocol import AstraError, parse_object, require
from astra.recovery_journal import ROOT, DurableCheckout, Journal, recover, status

INTERRUPTED = 61
ROLLBACK_INTERRUPTED = 62


def _one(base):
    report = status(base)
    require(len(report["transactions"]) == 1, "drill_scope")
    return report["transactions"][0]["transaction"]


def _child(mode):
    """Only the drill parent creates and selects this private temporary working directory."""
    base = Path.cwd()
    require(base.name.startswith("astra-journal-"), "drill_scope")
    if mode in ("restore", "interrupt_restore"):
        after = (lambda: os._exit(ROLLBACK_INTERRUPTED)) if mode == "interrupt_restore" else None
        print(json.dumps(recover(base, _one(base), after_write=after)))
        return
    require(mode in ("one", "two", "three", "intent"), "invalid_fault")
    require(not (base / "runtime").exists(), "drill_scope")

    class InterruptedCheckout(DurableCheckout):
        def _install(self, staged, name):
            super()._install(staged, name)
            if len(self._journal) == {"one": 1, "two": 2, "three": 3, "intent": 4}[mode]:
                os._exit(INTERRUPTED)

    with InterruptedCheckout("validated_quantity", base=base) as manager:
        manager.test("baseline")
        manager.create_plan(manager.objective, list(suite.TRIPLE), list(suite.CHECKS))
        for path, variant in zip(suite.TRIPLE, ("validated", "forward_quantity", "check_quantity")):
            manager.propose(path, variant)
        manager.validate()
        if mode == "intent":
            manager.store.variant = "validated"
            manager.store.count = 1
            manager.store.save("APPLYING")
            os._exit(INTERRUPTED)
        manager.apply(manager.preview()["change_id"])
    raise AstraError("fault_not_triggered")


def child(base, mode):
    env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR", "TEMP", "TMP")
           if key in os.environ}
    try:
        result = subprocess.run([sys.executable, "-I", "-B", "-S", str(Path(__file__).resolve()),
                                 mode], cwd=base, stdin=subprocess.DEVNULL, capture_output=True,
                                timeout=20, shell=False, env=env)
    except subprocess.TimeoutExpired:
        raise AstraError("drill_timeout") from None
    expected = {"restore": 0, "interrupt_restore": ROLLBACK_INTERRUPTED}.get(mode, INTERRUPTED)
    require(result.returncode == expected, "drill_exit")
    if mode == "restore":
        return parse_object(result.stdout)
    return {"exit": result.returncode}


def drill():
    with tempfile.TemporaryDirectory(prefix="astra-journal-") as directory:
        base = Path(directory)
        interrupted = child(base, "two")
        name = _one(base)
        journal = Journal(base, name).load()
        require(journal.phase == "APPLYING" and set(journal.inspect()) == set(suite.PAIR),
                "interruption_missing")
        again = child(base, "interrupt_restore")
        partial = Journal(base, name).load()
        require(partial.phase == "ROLLING_BACK" and set(partial.inspect()) == {suite.PRICE},
                "partial_restore_missing")
        resumed = child(base, "restore")
        repeated = child(base, "restore")
        require(resumed["restored"] == [suite.PRICE] and repeated["writes"] == 0
                and status(base)["status"] == "CLEAN" and not journal.load().inspect(),
                "drill_verification")
        return {"verified": True, "model_loaded": False, "write_exit": interrupted["exit"],
                "rollback_exit": again["exit"], "initial_changes": 2,
                "remaining_after_interrupt": 1, "resumed_writes": resumed["writes"],
                "repeat_writes": repeated["writes"], "status": "RESTORED"}


def recovery(operation, transaction=None):
    if operation == "demo":
        return drill()
    if operation == "status":
        return status(ROOT)
    require(operation == "restore", "unknown_operation")
    return recover(ROOT, transaction)


if __name__ == "__main__":
    _child(sys.argv[1])
