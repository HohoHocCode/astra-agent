"""Single-thread Z worker. It receives fresh source and queries without answer keys."""
import json
from pathlib import Path
import sys
from time import perf_counter

if __name__ == "__main__":
    packet = sys.stdin.buffer.read(1024 * 1024 + 1)
    if not packet or len(packet) > 1024 * 1024:
        sys.exit(2)
    sys.path.insert(0, str(Path.cwd() / "src"))

from astra.memory_schema import digest
from astra.planning_engine import execute
from astra.protocol import require
from astra.recovery_controller import investigate
from astra.recovery_diagnosis import describe
from astra.relevance import Search
from astra.repository_index import RepositoryIndex


def _trial(data, cap, arm):
    require(type(data) is dict and set(data) == {"project", "files", "query", "order"}
            and type(data["order"]) is int and data["order"] in (0, 1)
            and type(cap) is int and cap in (4, 6, 12)
            and arm in ("adaptive", "shallow", "budget", "index", "r01"),
            "invalid_recovery_request")
    query = data["query"]
    engine = Search(RepositoryIndex(data["files"]))
    start = perf_counter()
    report, raw, decisions, context = investigate(engine, query, cap, arm)
    ms = (perf_counter()-start)*1000
    parity = arm == "adaptive" and data["order"] == 0
    if parity:
        original = execute(Search(RepositoryIndex(data["files"])), query, "adaptive", cap)
        require(report == original, "adaptive_parity_failure")
    return dict(report=report, diagnosis=describe(report, raw, decisions), decisions=decisions,
                parity=parity, ms=ms, applied=False, context_bytes=context,
                index_checks=sum(d["checks"] for d in decisions))


def _batch(payload):
    require(type(payload) is dict and set(payload) == {"jobs", "policy"}, "invalid_payload")
    policy, jobs = payload["policy"], payload["jobs"]
    require(policy in (None, "shallow", "budget", "index", "r01")
            and type(jobs) is list and 0 < len(jobs) <= 96, "invalid_recovery_batch")
    rows = []
    for data, cap, arm in jobs:
        require(arm == (policy or "adaptive"), "recovery_copy_mismatch")
        rows.append([digest(data, cap, arm), _trial(data, cap, arm), None])
    return rows


if __name__ == "__main__":
    def refuse(event, args):
        if event in ("socket.connect", "socket.bind", "os.system", "subprocess.Popen"):
            raise PermissionError()

    sys.addaudithook(refuse)
    print(json.dumps(_batch(json.loads(packet)), separators=(",", ":")))
