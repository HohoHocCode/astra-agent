"""Opt-in research entry point. Requires an approved local installation and resources."""
import argparse
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from astra.live import LiveBackend
from astra.live_agent import EDIT_MODES, READ, REPAIR, investigate, trial
from astra.live_edits import REVIEW_CASES, check_preview, paired_review, review_only
from astra.live_inference import LEVELS, SCHEMAS, length, schema
from astra.live_probes import PROBES, try_probe
from astra.live_study import ARMS, study
from astra.protocol import AstraError, Message, Request, encode, require


def emit(**fields):
    print(encode(fields).decode(), flush=True)


def question(raw):
    require(0 < len(raw) <= 12288 and raw.strip(), "question_size")
    try:
        body = raw.decode("utf-8-sig").strip()
    except UnicodeError:
        raise AstraError("question_encoding") from None
    prompt = Request((Message("system", "Answer the coding question in the user's language. "
                              "You have no access to files, shell, tools, network or services."),
                      Message("user", body)), max_tokens=1024)
    require(len(encode(prompt.wire(True))) <= 65536, "context_limit")
    return prompt


def display(answer):
    return "".join(c for c in answer if c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cf"))


def run_batch(backend, args, record):
    if args.action == "cycle":
        require(backend.health()["loaded"] and len(backend.models()) == 1, "health")
        record("ownership", {"ok": True})
    elif args.action == "protocol":
        for name in (args.case or PROBES):
            record(name, try_probe(backend, name))
    elif args.action == "ask":
        reply = backend.stream(args.request, lambda _: None)
        require(not reply.message.calls, "unexpected_tool")
        args.answer = display(reply.message.content or "")
        record("local_answer", dict(ok=reply.finish == "stop", reason=reply.finish))
    elif args.action == "review":
        for position, name in enumerate(args.case or REVIEW_CASES):
            if args.paired:
                for key, row in paired_review(backend, name, args.checks[name],
                                              tested_first=bool(position % 2)):
                    record(key, row)
            else:
                record(name, review_only(backend, name, choice=args.choice, checks=args.checks.get(name)))
    elif args.action in ("readonly", "repair"):
        for name in (args.case or (READ if args.action == "readonly" else REPAIR)):
            result = (investigate(backend, name, verify=args.verify, guided=args.guided,
                                  linked=args.linked)
                      if args.action == "readonly" else trial(backend, name, mode=args.mode))
            record(name, result)
            if args.action == "repair" and not result["ok"]:
                break
    elif args.action == "improve":
        from astra.self_study import generate
        generate(backend, args.items, args.retry, record)
    elif args.action == "public":
        from astra.public_pilot import prediction

        for item in args.items:
            reply = backend.stream(item.request, lambda _: None)
            # "ok" here denotes a completed sample, never code/test correctness.
            mode = "review" if args.review else "checklist" if args.checklist else "greedy"
            record(item.key, {"ok": True, "reason": "ungraded", "mode": mode,
                              "dataset": args.dataset,
                              "prediction": prediction(args.dataset, reply)})
    elif args.action == "revise":
        from astra import project_check
        from astra.public_pilot import prediction

        for item in args.items:
            reply = backend.stream(item.request, lambda _: None)
            exposure = ({"exposure": project_check.assignment(item.key, args.mode)[1]}
                        if args.mode in project_check.WAVES else {})
            record(item.key, dict(ok=True, reason="ungraded", mode=args.mode, originals=args.files,
                                  prediction=prediction("exercises", reply), **exposure))
    elif args.action == "study":
        for index in args.index:
            for arm in args.arm:
                result = study(backend, args.split, index, arm, budget=args.budget,
                               revision=args.revision)
                record(f"{args.split}-{index:02}-{arm}", result)
    elif args.action == "schema":
        for block in args.block:
            start = block % len(SCHEMAS)
            for style in SCHEMAS[start:] + SCHEMAS[:start]:
                for warm in (False, True):
                    record(f"{block}-{style}-{'repeat' if warm else 'first'}",
                           schema(backend, style, block, warm))
    elif args.action == "length":
        for level in args.level:
            item = length(backend, level)
            record(f"{level}k", item)
            if not item["within_model"] or not item["ok"]:
                break


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="action", required=True)
    modes.add_parser("doctor", help="Verify the installation without starting the engine")
    modes.add_parser("cycle", help="Verify cold load, authenticated health and shutdown")
    modes.add_parser("ask", help="One UTF-8 question on stdin, no tools, 12 KiB maximum")
    protocol = modes.add_parser("protocol", help="Use live chat completions and fresh tool codes")
    protocol.add_argument("--case", choices=PROBES, action="append")
    review = modes.add_parser("review", help="Disconnected review of correct and incorrect diffs")
    review.add_argument("--case", choices=REVIEW_CASES, action="append")
    review.add_argument("--choice", action="store_true", help="Require an apply or decline decision")
    review.add_argument("--tests", action="store_true", help="Show precomputed fixture test counts")
    review.add_argument("--paired", action="store_true", help="Same inert ID with and without test counts")
    for name, cases in (("readonly", READ), ("repair", REPAIR)):
        cmd = modes.add_parser(name)
        cmd.add_argument("--case", choices=cases, action="append")
        if name == "readonly":
            group = cmd.add_mutually_exclusive_group()
            group.add_argument("--verify", action="store_true", help="Add a cross-file evidence reminder")
            group.add_argument("--guided", action="store_true", help="Describe symbol search steps")
            group.add_argument("--linked", action="store_true", help="Budget two import lookups within six reads")
        else:
            cmd.add_argument("--mode", choices=EDIT_MODES, default="baseline")
    improve = modes.add_parser("improve", help="Propose one function in isolation, never apply changes")
    improve.add_argument("--retry", nargs="+", default=[], help="Released initial ledger basenames")
    improve.add_argument("--case", action="append", help="Registered function ID in study order")
    public = modes.add_parser("public", help="Generate only, grade with public_pilot.py")
    from astra.public_pilot import IDS
    public.add_argument("dataset", choices=(*IDS, "exercises", "projects"))
    public.add_argument("part", choices=("first", "rest", "all", "chunk"))
    public.add_argument("--review", action="store_true", help="Boundary prompt on EvalPlus follow-ups only")
    public.add_argument("--checklist", action="store_true", help="Action inventory on BFCL follow-ups")
    public.add_argument("--range", nargs=2, type=int, metavar=("START", "STOP"),
                        help="Zero-based [start, stop) slice for chunk")
    revise = modes.add_parser("revise", help="One independent retry on failed public modules")
    from astra.feedback import MODES
    from astra.project_check import WAVES
    revise.add_argument("mode", choices=(*MODES, *WAVES))
    revise.add_argument("files", nargs="+", help="Released first-attempt basenames")
    revise.add_argument("--case", action="append", help="Only a previously failed module")
    experiment = modes.add_parser("study", help="Paired trials on a registered synthetic tree")
    experiment.add_argument("--split", choices=("dev", "check"), default="dev")
    experiment.add_argument("--index", type=int, choices=range(64), action="append", required=True)
    experiment.add_argument("--arm", choices=ARMS, action="append", required=True)
    experiment.add_argument("--budget", type=int, choices=(4, 6, 12), default=6)
    experiment.add_argument("--revision", choices=("base", "rename", "refresh", "drift"),
                            default="base")
    sizes = modes.add_parser("length", help="Incremental synthetic context retrieval")
    sizes.add_argument("level", nargs="+", choices=LEVELS, type=int)
    schemas = modes.add_parser("schema", help="Tool schema overhead and exact repeats")
    schemas.add_argument("block", nargs="+", type=int, choices=range(9))
    return cli


def execute(args):
    # Only aggregate measurements. A closed ledger needs an explicit successful release.
    if args.action == "ask":
        if sys.stdin.isatty():
            print("One question, then Enter:", file=sys.stderr, flush=True)
            args.request = question(sys.stdin.readline(12289).encode("utf8"))
        else:
            args.request = question(sys.stdin.buffer.read(12289))
    if args.action == "schema":
        require(len(set(args.block)) == len(args.block) <= 3, "schema_blocks")
    if args.action == "length":
        require(args.level == list(LEVELS[:len(args.level)]), "scale_in_order")
    if args.action == "study":
        require(len(set(args.index)) == len(args.index) and len(set(args.arm)) == len(args.arm)
                and len(args.index) * len(args.arm) <= 24, "unpaired_trials")
    if args.action == "repair" and args.mode == "typed":
        require(args.case == ["checkout"], "typed_checkout_only")
    if args.action == "review":
        require(not args.paired or not (args.choice or args.tests), "paired_review_flags")
        if args.case:
            require(len(args.case) == len(set(args.case)), "duplicate_review")
        args.checks = ({case: check_preview(case) for case in (args.case or REVIEW_CASES)}
                       if args.tests or args.paired else {})
    if args.action == "improve":
        from astra.self_study import prompts
        args.items = prompts(args.retry, args.case)
    if args.action == "public":
        from astra import polyglot, public_pilot
        require(not args.review or args.dataset in public_pilot.EXTENDED, "review_scope")
        require(not args.checklist or args.dataset in public_pilot.SELECTION, "checklist_scope")
        batch = (polyglot.prompts(confirm=args.dataset == "projects")
                 if args.dataset in ("exercises", "projects")
                 else public_pilot.prompts(args.dataset, review=args.review, checklist=args.checklist))
        if args.part == "chunk":
            require(args.range and 0 <= args.range[0] < args.range[1] <= len(batch), "chunk_range")
            args.items = batch[slice(*args.range)]
        else:
            require(args.range is None, "chunk_range")
            args.items = {"first": batch[:1], "rest": batch[1:], "all": batch}[args.part]
    if args.action == "revise":
        from astra import feedback, project_check
        study = project_check if args.mode in project_check.WAVES else feedback
        args.items = study.examples(args.files, args.mode, args.case)
    backend = LiveBackend()
    started = time.monotonic()
    backend.preflight()
    try:
        emit(screen=backend.screen, verified=True)
        if args.action == "doctor":
            backend.shutdown()
            return 0
        samples = backend.wait_for_cpu()
        if samples:
            emit(resampled=samples, screen=backend.screen)
        if not backend.screen["candidate"]:
            backend.shutdown()
            emit(deferred="host_busy", engine_started=False)
            return 3
        base = ROOT / "private" / "runs"
        require(base.resolve() == base, "results_path")
        base.mkdir(parents=True, exist_ok=True)
        dest = base / f"{args.action}-{time.time_ns()}.jsonl"
        emit(ledger=dest.name)
        with dest.open("xb") as log:
            def note(**data):
                log.write(encode(data) + b"\n")
                log.flush()

            note(operation=args.action, screen=backend.screen)
            offset = 0
            passed = True

            def record(name, result):
                nonlocal offset, passed
                rows = backend.rows[offset:]
                offset = len(backend.rows)
                note(case=name, result=result, rows=rows)
                passed &= bool(result["ok"])
                emit(case=name, ok=result["ok"], reason=result.get("reason"), turns=len(rows),
                     seconds=round(sum(r["total_s"] for r in rows), 2))

            try:
                backend.start()
                note(startup=backend.ready)
                emit(started=True, startup_s=backend.ready["startup_including_checks_s"])
                run_batch(backend, args, record)
                require(offset == len(backend.rows), "unrecorded_turn")
                backend.shutdown()
                require(backend.release["turns"] == offset, "release_count")
                note(release=backend.release)
                emit(release=backend.release, elapsed_s=round(time.monotonic() - started, 3))
                if args.action == "ask":
                    print(args.answer, flush=True)
                return 0 if passed else 2
            except BaseException as exc:
                note(aborted=True, stage=backend.events[-1] if backend.events else {},
                     error=exc.code if isinstance(exc, AstraError) else type(exc).__name__,
                     pending=len(backend.rows) - offset)
                raise
    except BaseException:
        if backend.events:
            emit(last_event=backend.events[-1])
        raise
    finally:
        backend.cancel()


def main():
    args = parser().parse_args()
    try:
        return execute(args)
    except AstraError as exc:
        emit(error=exc.code, status=exc.status)
    except (OSError, ValueError) as exc:
        emit(error=type(exc).__name__)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
