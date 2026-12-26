"""Opt-in, task-local exclusive timers. Never collect SQL, queries or payloads."""
from collections import Counter
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from math import ceil
from statistics import median
from time import perf_counter_ns

from .protocol import require


PHASES = ("path_check", "connection_open", "connection_setup", "schema_check",
          "begin", "limits", "lookup", "validation", "extraction", "record",
          "commit", "rollback", "close")
_ACTIVE = ContextVar("storage_profiler", default=None)


def distribution(values):
    return {"p50_ms": round(median(values), 4),
            "p95_ms": round(sorted(values)[ceil(len(values)*.95)-1], 4)}


class Profiler:
    """One profiler per synchronous task or session. Charge each interval once."""

    def __init__(self, clock=perf_counter_ns):
        self.clock = clock
        self.ns = Counter()
        self.counts = Counter()
        self.stack = []
        self.elapsed = None

    def __enter__(self):
        require(self.elapsed is None and _ACTIVE.get() is None, "invalid_profile")
        self.start = self.clock()
        self.token = _ACTIVE.set(self)
        return self

    def __exit__(self, *exc):
        _ACTIVE.reset(self.token)
        self.elapsed = self.clock()-self.start
        require(not self.stack and sum(self.ns.values()) <= self.elapsed, "invalid_intervals")

    @contextmanager
    def measure(self, name):
        require(name in PHASES and _ACTIVE.get() is self, "invalid_timer")
        start = self.clock()
        self.stack.append(0)
        try:
            yield
        finally:
            duration = self.clock()-start
            self.ns[name] += duration-self.stack.pop()
            self.counts[name] += 1
            if self.stack:
                self.stack[-1] += duration

    def report(self):
        require(self.elapsed is not None, "unfinished_profile")
        accounted = sum(self.ns.values())
        def ms(t):
            return round(t/1e6, 6)
        return {**{p+"_ms": ms(self.ns[p]) for p in PHASES},
                "total_ms": ms(self.elapsed), "memory_ms": ms(accounted),
                "other_ms": ms(self.elapsed-accounted),
                "connection_opens": self.counts["connection_open"],
                "connection_closes": self.counts["close"],
                "commits": self.counts["commit"], "rollbacks": self.counts["rollback"],
                "records": self.counts["record"]}


@contextmanager
def span(name):
    current = _ACTIVE.get()
    if current is None:
        yield
    else:
        with current.measure(name):
            yield


def timed(name):
    def wrap(fn):
        @wraps(fn)
        def instrumented(*args, **kwargs):
            current = _ACTIVE.get()
            if current is None:
                return fn(*args, **kwargs)
            with current.measure(name):
                return fn(*args, **kwargs)
        return instrumented
    return wrap
