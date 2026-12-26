"""Profile original per-operation Hybrid on development sessions only."""
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter_ns

from .experience_eval import probe
from .experience_fixture import DEV
from .experience_workload import RATES, _schedule
from .memory_profiler import PHASES, Profiler, distribution
from .protocol import AstraError, require


def _processes():
    """Separate interpreter and CLI round trips. No database or shell."""
    script = str(Path(__file__).resolve().parents[2] / "run.py")
    variants = {"empty_python": ("-c", "pass"),
                "plan_off": (script, "plan", "run", "--task", "P11", "--memory", "off")}
    totals = {key: [] for key in variants}
    with tempfile.TemporaryDirectory(prefix="astra-startup-") as tmp:
        for _ in range(5):
            for label, args in variants.items():
                start = perf_counter_ns()
                try:
                    result = subprocess.run([sys.executable, "-I", "-B", "-S", *args],
                                            cwd=tmp, shell=False, timeout=25, stdin=subprocess.DEVNULL,
                                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except subprocess.TimeoutExpired:
                    raise AstraError("process_timeout") from None
                require(result.returncode == 0, "process_failed")
                totals[label].append((perf_counter_ns()-start)/1e6)
    return {label: distribution(times) for label, times in totals.items()}


def profile():
    rates = {}
    sessions = []
    for rate in RATES:
        rows = []
        for _ in range(5):
            seen = set()
            writes = reads = 0
            with tempfile.TemporaryDirectory(prefix="astra-profile-") as tmp:
                root = Path(tmp)
                with Profiler() as profiler:
                    for key in _schedule(DEV, rate):
                        r = probe(root, key, "hybrid", 12, learn=key not in seen)
                        require(r["correct"] and not r["invalid_uses"], "profile_probe_failed")
                        seen.add(key)
                        writes += r["write_ms"]
                        reads += r["read_ms"]
            info = profiler.report()
            require(info["connection_opens"] == info["connection_closes"], "storage_leak")
            rows.append({**info, "write_total_ms": writes, "read_total_ms": reads})
        sessions.extend(rows)
        rates[str(rate)] = {k: distribution([row[k] for row in rows]) for k in rows[0] if k.endswith("_ms")}
        for count in ("connection_opens", "connection_closes", "commits", "records"):
            require(len({r[count] for r in rows}) == 1, "unstable_storage_count")
            rates[str(rate)][count] = rows[0][count]
    # Inclusive write time is compared with inclusive read + write time.
    # It is never added to the exclusive breakdown.
    write = sum(r["write_total_ms"] for r in sessions)
    access = write + sum(r["read_total_ms"] for r in sessions)
    require(access > 0, "empty_profile")
    return {"mode": "storage-profile", "split": "dev", "verified": True, "safe": True,
            "model_loaded": False, "model_score": None, "comparisons": len(sessions)*16,
            "rates": rates, "write_share": round(write/access, 5),
            "measure_selective": write/access >= .20,
            "exclusive_ms": {k: round(sum(r[k+"_ms"] for r in sessions), 4) for k in PHASES},
            "startup": _processes()}
