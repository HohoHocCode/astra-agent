"""Read-only G views. The full report recomputes the frozen grid."""
from .protocol import require
from .recovery_transfer_failures import CODES
from .recovery_transfer_fixture import ALL, DEV
from .recovery_transfer_registry import FLAGS, overview, preflight, preview
from .recovery_transfer_runner import run


def dispatch(operation):
    dry = {"overview": overview, "preflight": preflight, "preview": preview}
    if operation in dry:
        return dry[operation]()
    if operation == "reliability":
        from .recovery_transfer_reliability import reliability
        return {**FLAGS, **reliability()}
    require(operation in ("coverage", "compare", "failures", "evaluate", "report"),
            "bad_transfer_command")
    result = run(ALL if operation in ("evaluate", "report") else DEV)
    if operation in ("coverage", "failures"):
        fields = ("trials", "projects", "parity_checks", "verdict", "workspace",
                  "cleanup_verified", "rollback_verified", "elapsed_ms", operation)
        view = {k: result[k] for k in fields}
        if operation == "failures":
            view["codes"] = CODES
        return dict(FLAGS, **view, view=operation)
    return dict(result, codes=CODES)


def markdown(result):
    lines = ["# Independent R01 evaluation", "", f"**{result['verdict']}**", "",
             f"{result['trials']} timed trials and {result['parity_checks']} baseline replays.",
             "", "| Cohort | Cap | Adaptive | Shallow | Budget | Index | R01 | Gains | Lost |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name in ("mixed_dev", "stress_dev", "mixed_check", "stress_check"):
        if name not in result["splits"]:
            continue
        for cap, block in result["splits"][name]["by_cap"].items():
            counts = [str(block["methods"][arm]["correct"]) + "/" + str(block["pairs"])
                      for arm in ("adaptive", "shallow", "budget", "index", "r01")]
            lines.append(f"| {name} | {cap} | " + " | ".join(counts)
                         + f" | {block['gains']} | {block['lost_correct']} |")
    lines += ["", "Counts include correct refusals. Each project contributes once per cap.",
              "", "| Cohort | Pairs | Dead ends | Opportunity | Eligible | Changed | Helpful | Harmful | Missed |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, row in result["coverage"].items():
        if "_" in name:
            lines.append(f"| {name} | " + " | ".join(str(row[k]) for k in (
                "pairs", "dead", "opportunity", "eligible", "interventions", "helpful",
                "harmful", "missed")) + " |")
    if "check" in result["splits"]:
        lines += ["", f"Mixed Check gains at 12 calls {result['mixed_gains_12']}. "
                  f"Families {', '.join(result['gain_families']) or 'none'}."]
        for arm, match in result["head_to_head"].items():
            lines.append(f"R01 versus {arm} at 12 on Mixed Check, {match['wins']} wins, "
                         f"{match['losses']} losses and {match['ties']} ties.")
    lines += ["", "Synthetic CPU projects. See JSON for reasons, timing and costs.",
              "Human review required. Planner unchanged."]
    return "\n".join(lines)
