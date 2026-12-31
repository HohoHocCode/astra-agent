"""Optional read-only repository review. No implicit downloads, indexing or live model."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from astra.context_builder import BUDGETS
from astra.protocol import AstraError
from astra.repo_evidence import packet, render
from astra.repo_process import exclusive, lease_only
from astra.repo_provider import Observation, PINS, PROJECTS, question
from astra.repo_sources import load_project, provision
from astra.repo_workspace import MODES, change_drill, optional_adapter, prepare
from astra.retrieval_router import ARMS, Router, direct


def parser():
    top = argparse.ArgumentParser(description=__doc__)
    options = top.add_subparsers(dest="action", required=True)
    options.add_parser("fetch", help="Explicit download of a pinned MIT archive").add_argument(
        "project", choices=tuple(PINS))
    check = options.add_parser("verify-citations", help="Check a v3 JSON reply on stdin")
    check.add_argument("project", choices=PROJECTS)
    check.add_argument("query")
    check.add_argument("--sha256", required=True, help="Trusted digest from --format request")
    check.add_argument("--arm", choices=("graph", "bm25"), default="graph")
    check.add_argument("--recover", action="store_true")
    for name in ("inventory", "index", "refresh", "change-drill", "status", "brief",
                 "search", "context", "symbol", "why", "risk", "impacted-tests"):
        cmd = options.add_parser(name)
        cmd.add_argument("project", choices=("fixture",) if name == "change-drill" else PROJECTS)
        if name != "inventory":
            cmd.add_argument("--mode", choices=MODES, default="fast")
        if name in ("search", "brief"):
            cmd.add_argument("query")
        if name == "brief":
            cmd.add_argument("--builder", choices=("v1", "v2", "v3"), default="v1",
                             help="v2 statements or v3 numbered blocks (micro only)")
            cmd.add_argument("--recover", action="store_true",
                             help="Allow v3 to recover one explicitly named file")
            cmd.add_argument("--arm", choices=ARMS, default="graph")
            cmd.add_argument("--profile", choices=tuple(BUDGETS), default="micro")
            cmd.add_argument("--format", choices=("json", "markdown", "prompt", "request"),
                             default="json")
        if name in ("context", "symbol", "why", "risk", "impacted-tests"):
            cmd.add_argument("path", help="One Python file inside the selected snapshot")
        if name == "symbol":
            cmd.add_argument("name", help="Exact Astra symbol, e.g. Class.method")
        if name == "context":
            cmd.add_argument("--symbol", help="Ask about one validated symbol in this file")
    return top


def brief(project, args):
    build = packet
    if getattr(args, "builder", "v1") == "v3":
        from astra.context_builder_v3 import build as numbered
        if args.profile != "micro":
            raise AstraError("v3_micro_required")
        return numbered(project, args.query, args.arm, recover=args.recover)[0]
    if getattr(args, "recover", False) or getattr(args, "format", None) == "request":
        raise AstraError("v3_required")
    if getattr(args, "builder", "v1") == "v2":
        if args.profile != "micro":
            raise AstraError("v2_micro_required")
        from astra.context_builder_v2 import brief as build
    query = question(args.query)
    native = Router(project.index, query)
    if args.arm in ("graph", "bm25") or (args.arm == "routed" and
            direct(project.index, query, native.select("graph").hits)):
        return build(project, native, args.arm, args.profile)
    provider, reason = optional_adapter(project, args.mode)
    if provider:
        try:
            with exclusive():
                return build(project, Router(project.index, query, provider), args.arm, args.profile)
        except AstraError as exc:
            if exc.code not in ("cpu_busy", "memory_busy", "runtime_busy", "storage_low",
                                "host_unknown", "windows_required"):
                raise
            reason = exc.code

    class Unavailable:
        def observe(self, prompt):
            return Observation(project.index.digest, prompt, (), reason)

    return build(project, Router(project.index, query, Unavailable()), args.arm, args.profile)


def execute(args):
    action = args.action
    if action == "fetch":
        # A capped, verified archive read only. No indexing, model or provider startup.
        with lease_only():
            return provision(args.project)
    project = load_project(args.project)
    if action == "inventory":
        return project.identity()
    if action == "verify-citations":
        from astra.repo_citations import REPLY_LIMIT, verify_reply
        return verify_reply(project, args.query, args.arm, args.sha256,
                            sys.stdin.buffer.read(REPLY_LIMIT + 1), recover=args.recover)
    if action == "brief":
        if getattr(args, "builder", "v1") == "v3":
            from astra.repo_citations import display
            return display(brief(project, args), args.format)
        return render(brief(project, args), args.format)
    with exclusive():
        if action == "index":
            return prepare(project, args.mode)
        if action == "change-drill":
            return change_drill(project, args.mode)
        provider, reason = optional_adapter(project, args.mode)
        if not provider:
            raise AstraError(reason)
        if action == "status":
            return provider.status()
        if action == "search":
            return dict(paths=provider.search(args.query), source=project.identity())
        if action == "refresh":
            return provider.transport.refresh()
        if action == "context":
            return provider.context(args.path, args.symbol)
        if action == "symbol":
            return provider.symbol(args.path, args.name)
        return provider.inspect(action, args.path)


def main():
    args = parser().parse_args()
    try:
        output = execute(args)
        print(output if type(output) is str else json.dumps(output, indent=2))
        return 0
    except (AstraError, OSError, UnicodeError) as exc:
        print(json.dumps({"error": exc.code if isinstance(exc, AstraError) else "local_io"}),
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    # Windows redirected stdout can default to a legacy code page. Keep the
    # wire bytes identical to the UTF-8 prompt size checked by the controller.
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    raise SystemExit(main())
