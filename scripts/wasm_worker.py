"""Internal WASI grader. Each solution gets a new store with only the guest stdlib."""
import json
import math
import sys
import threading
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "host"))

DRIVER = r"""
import contextlib, io, json, sys
data = json.loads(sys.argv[1])
env = {"__name__": "solution"}
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    exec(compile(data["code"], "solution.py", "exec"), env)
    answer = env[data["entry"]]
    results = []
    def pack(x):
        if isinstance(x, tuple):
            return {"tuple": [pack(i) for i in x]}
        if isinstance(x, list):
            return [pack(i) for i in x]
        if type(x) not in (str, int, float, bool, type(None)):
            raise ValueError("result type")
        return x
    for args in data["inputs"]:
        if data["key"] in ("Mbpp/2", "Mbpp/470"):
            args = [tuple(i) for i in args]
        if data["key"] == "Mbpp/445":
            args = [tuple(tuple(i) for i in seq) for seq in args]
        results.append(pack(answer(*args)))
print(json.dumps(results, allow_nan=False, separators=(",",":")))
"""

PROJECT_DRIVER = r"""
import contextlib, io, json, sys, types, unittest
data = json.loads(sys.argv[1])
candidate = types.ModuleType(data['entry'])
tests = types.ModuleType("project_tests")
sys.modules[candidate.__name__] = candidate
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    exec(compile(data["code"], "candidate.py", "exec"), vars(candidate))
    exec(compile(data["tests"], "suite.py", "exec"), vars(tests))
    suite = unittest.defaultTestLoader.loadTestsFromModule(tests)
    result = unittest.TestResult()
    suite.run(result)
counts = [result.testsRun, len(result.failures), len(result.errors),
          len(result.skipped), len(result.expectedFailures), len(result.unexpectedSuccesses)]
if data.get("names"):
    failed = [getattr(t, "_testMethodName", "") for t, _ in result.failures + result.errors]
    print(json.dumps([[counts, failed]]))
else:
    print(json.dumps([counts]))
"""


def unpack(value):
    if isinstance(value, list):
        return [unpack(i) for i in value]
    if isinstance(value, dict):
        if value.keys() != {"tuple"} or not isinstance(value["tuple"], list):
            raise ValueError("bad type")
        return tuple(unpack(i) for i in value["tuple"])
    if type(value) is float and not math.isfinite(value):
        raise ValueError("bad number")
    return value


def matches(actual, expected, key, atol):
    if key in ("Mbpp/2", "Mbpp/7"):
        return set(actual) == set(expected)
    if actual == expected:
        return True
    if type(expected) is float and type(actual) is float:
        return abs(actual - expected) <= (atol or 1e-6) + 1e-7 * abs(expected)
    if (key == "HumanEval/21" and type(actual) is type(expected)
            and isinstance(expected, (list, tuple)) and len(actual) == len(expected)
            and all(type(e) is float for e in expected)):
        return all(type(a) in (float, int) and abs(a - e) <= (atol or 1e-6) + 1e-7 * abs(e)
                   for a, e in zip(actual, expected, strict=True))
    return False


class Guest:
    def __init__(self):
        import wasmtime as w
        self.w = w
        cfg = w.Config()
        cfg.consume_fuel = True
        cfg.epoch_interruption = True
        cfg.wasm_threads = False
        cfg.parallel_compilation = False
        cfg.cranelift_opt_level = "none"
        self.engine = w.Engine(cfg)
        self.module = w.Module.from_file(self.engine, str(ROOT / "guest" / "python.wasm"))
        if any(i.module != "wasi_snapshot_preview1" for i in self.module.imports):
            raise ValueError("unsupported import")
        self.linker = w.Linker(self.engine)
        self.linker.define_wasi()

    def call(self, row, code, inputs, *, fuel=4_000_000_000, names=False):
        w = self.w
        wasi = w.WasiConfig()
        payload = dict(key=row["key"], code=code, entry=row["entry"], inputs=inputs)
        if "tests" in row:
            payload["tests"] = row["tests"]
            payload["names"] = names
        driver = PROJECT_DRIVER if "tests" in row else DRIVER
        wasi.argv = ["python.wasm", "-B", "-s", "-S", "-P", "-X", "utf8", "-c", driver,
                     json.dumps(payload, allow_nan=False)]
        wasi.env = [("PYTHONHOME", "/guest"), ("PYTHONHASHSEED", "0")]
        wasi.preopen_dir(str(ROOT / "guest" / "lib"), "/guest/lib", fs_mutable=False)
        output = bytearray()

        def read(chunk):
            if len(output) + len(chunk) > 2 << 20:
                return -1
            output.extend(chunk)
            return len(chunk)

        wasi.stdout_custom = read
        with w.Store(self.engine) as store:
            store.set_limits(memory_size=96 << 20, instances=2, memories=1, tables=2)
            store.set_fuel(fuel)
            store.set_epoch_deadline(1)
            store.set_wasi(wasi)
            timer = threading.Timer(10, self.engine.increment_epoch)
            timer.start()
            try:
                instance = self.linker.instantiate(store, self.module)
                instance.exports(store)["_start"](store)
            except w.ExitTrap as exc:
                if exc.code:
                    raise ValueError("guest_error") from None
            finally:
                timer.cancel()
                timer.join()
        result = json.loads(bytes(output))
        if type(result) is not list or len(result) != len(inputs):
            raise ValueError("output_count")
        return unpack(result)

    def evaluate_split(self, row, code, inputs):
        if row["key"] != "HumanEval/36":
            return self.call(row, code, inputs)
        # The largest individual case passed with the original limits. Split
        # the cumulative loop workload, preserving every input and its order.
        results, batch, cost = [], [], 0
        for item in inputs:
            work = abs(item[0])
            if batch and cost + work > 560000:
                results.extend(self.call(row, code, batch))
                batch, cost = [], 0
            batch.append(item)
            cost += work
        if batch:
            results.extend(self.call(row, code, batch))
        return results

    def function_checks(self, row):
        """Send only inputs to the new guest. Match canonical output outside its store."""
        inputs, expected = row["inputs"], row["expected"]
        if not (row["entry"] == "_probe" and 0 < len(inputs) == len(expected) <= 32
                and all(type(x) is str for x in expected)):
            raise ValueError("invalid function checks")
        cut = row["visible"]
        if not 0 < cut <= len(inputs):
            raise ValueError("split")
        passed, reason = [], "correct"
        for lo, hi in ((0, cut), (cut, len(inputs))):
            if lo == hi:
                continue
            try:
                actual = self.call(row, row["candidate"], inputs[lo:hi])
                passed.extend(type(a) is str and a == e
                              for a, e in zip(actual, expected[lo:hi], strict=True))
                if not all(passed) and reason == "correct":
                    reason = "mismatch"
            except (ValueError, TypeError, OverflowError, RecursionError,
                    self.w.Trap, self.w.WasmtimeError) as exc:
                passed.extend([False] * (hi - lo))
                reason = type(exc).__name__
        return dict(key=row["key"], outcomes=passed, reason=reason)

    def grade(self, row):
        out = dict(key=row["key"])
        if row.get("operation") == "function_checks":
            return self.function_checks(row)
        if "tests" in row:
            target = [row["expected"], 0, 0, 0, 0, 0]
            if self.call(row, row["reference"], [[]]) != [target]:
                raise ValueError("invalid project oracle")
            names = row.get("feedback") is True
            failed = []
            try:
                output = self.call(row, row["candidate"], [[]], names=names)[0]
                if names:
                    counts, failed = output
                    if (not isinstance(failed, list) or len(failed) > row["expected"]
                            or not all(isinstance(n, str) and len(n) <= 200 for n in failed)):
                        raise ValueError("invalid names")
                else:
                    counts = output
                if (not isinstance(counts, list) or len(counts) != 6 or
                        not all(type(i) is int and 0 <= i <= 1000 for i in counts)):
                    raise ValueError("invalid test counts")
            except (ValueError, TypeError, OverflowError, RecursionError,
                    self.w.Trap, self.w.WasmtimeError):
                counts, failed = None, []
            return dict(key=row["key"], ok=counts == target, counts=counts,
                        expected=target[0], **({"failed": failed} if names else {}))
        for part in ("base", "plus"):
            inputs = row[part]
            expected = self.evaluate_split(row, row["reference"], inputs)
            try:
                actual = self.evaluate_split(row, row["candidate"], inputs)
                correct = sum(matches(a, e, row["key"], row["atol"]) for a, e in
                              zip(actual, expected, strict=True))
                reason = "correct" if correct == len(inputs) else "mismatch"
            except (ValueError, TypeError, OverflowError, RecursionError,
                    self.w.Trap, self.w.WasmtimeError) as exc:
                correct, reason = 0, type(exc).__name__
            out[part] = dict(passed=correct, total=len(inputs), reason=reason)
        out["ok"] = all(out[k]["reason"] == "correct" for k in ("base", "plus"))
        return out

    def reference(self, row):
        """Diagnose reference failures without treating them as candidate mistakes."""
        status = {"key": row["key"], "ok": True}
        for part in ("base", "plus"):
            inputs = row[part]
            reason = "correct"
            passed = 0
            try:
                expected = self.evaluate_split(row, row["reference"], inputs)
                second = self.evaluate_split(row, row["reference"], inputs)
                passed = sum(matches(a, b, row["key"], row["atol"])
                             for a, b in zip(expected, second, strict=True))
                if passed != len(inputs):
                    reason = "inconsistent"
            except self.w.Trap as exc:
                tag = exc.trap_code
                reason = tag.name if tag is not None else "trap"
            except (ValueError, TypeError, OverflowError, RecursionError, self.w.WasmtimeError) as exc:
                reason = type(exc).__name__
            status[part] = dict(passed=passed, total=len(inputs), reason=reason)
            status["ok"] &= reason == "correct"
        return status

    def controls(self):
        row = dict(key="fixture", entry="f", reference="def f(x): return x+1",
                   candidate="def f(x): return x+1", base=[[1]], plus=[[2], [3]], atol=0)
        good = self.grade(row)
        bad = self.grade(dict(row, candidate="def f(x): return 2"))
        if not good["ok"] or bad["ok"] or bad["base"]["passed"] != 1:
            raise ValueError("control")
        try:
            self.call(row, "def f(x):\n while True: pass", [[4]], fuel=400_000_000)
        except self.w.Trap:
            return {"ok": True, "controls": 3}
        raise ValueError("budget")


def main():
    if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
        raise ValueError("isolation")
    req = json.loads(sys.stdin.buffer.read(8 << 20))
    guest = Guest()
    if req["controls"]:
        return guest.controls()
    run = guest.reference if req.get("reference") else guest.grade
    return dict(ok=True, results=[run(row) for row in req["tasks"]])


if __name__ == "__main__":
    try:
        result = main()
    except Exception as exc:
        print(json.dumps({"ok": False, "error": type(exc).__name__}), flush=True)
        raise SystemExit(1)
    print(json.dumps(result), flush=True)
