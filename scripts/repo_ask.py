"""Ask the local guarded model one repository question. Preview by default."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from astra.context_builder_v3 import build
from astra.diagnostics import snapshot
from astra.ledgers import decode_run
from astra.live import LiveBackend
from astra.protocol import AstraError, encode, require
from astra.repo_citations import envelope, request, verify_reply
from astra.repo_process import lease_only
from astra.repo_provider import PROJECTS
from astra.repo_sources import load_project


def generate(prompt):
    """One attempt. Validate the release in memory without logging source or a reply."""
    backend = LiveBackend()
    try:
        backend.preflight()
        backend.wait_for_cpu()
        if not backend.screen["candidate"] or (snapshot().available_gib or 0) < 5.85:
            backend.shutdown()
            raise AstraError("host_busy")
        backend.start()
        answer = backend.stream(prompt, lambda fragment: None)
        backend.shutdown()
        require(len(backend.rows) == 1 and not answer.message.calls, "unverified_reply")
        events = [
            dict(operation="repoask", screen=backend.screen),
            dict(startup=backend.ready),
            dict(case="local_answer", result=dict(ok=answer.finish == "stop"), rows=backend.rows),
            dict(release=backend.release),
        ]
        decode_run(b"".join(encode(line) + b"\n" for line in events), "repoask")
        turn = backend.rows[0]
        require(answer.finish == turn["finish"] == "stop" and turn["calls"] == 0,
                "incomplete_answer")
        return answer.message.content, dict(prompt_tokens=turn["prompt"],
                                            completion_tokens=turn["generated"],
                                            seconds=turn["total_s"], released=True)
    finally:
        backend.cancel()


def execute(args):
    brief, locations = build(load_project(args.project), args.query, args.arm, recover=args.recover)
    prepared = envelope(brief)
    if not args.live:
        return dict(preview=True, engine_started=False, blocks=len(locations),
                    recovered=brief["recovered"], prompt_sha256=prepared["sha256"],
                    prompt_bytes=prepared["prompt_bytes"])
    require(locations, "no_evidence")
    with lease_only():
        raw, run = generate(request(brief))
    result = verify_reply(load_project(args.project), args.query, args.arm, prepared["sha256"],
                          raw, recover=args.recover)
    return dict(result, run=run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", choices=PROJECTS)
    parser.add_argument("query")
    parser.add_argument("--arm", choices=("graph", "bm25"), default="graph")
    parser.add_argument("--recover", action="store_true", help="Allow one named file recovery")
    parser.add_argument("--live", action="store_true", help="Start one guarded local inference")
    args = parser.parse_args()
    try:
        print(json.dumps(execute(args), ensure_ascii=False, indent=2))
        return 0
    except (AstraError, OSError, UnicodeError) as exc:
        code = exc.code if isinstance(exc, AstraError) else "local_io"
        print(json.dumps(dict(error=code)), file=sys.stderr)
        return 3 if code == "host_busy" else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    raise SystemExit(main())
