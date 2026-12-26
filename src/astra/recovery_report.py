"""Offline reports for the explicitly selected recovery study."""
from .protocol import require
from .recovery_evaluation import ARMS, _FLAGS, explain, overview, preflight, run
from .recovery_fixture import ALL, DEV


def _view(operation, key, cap):
    result = explain(key, cap)
    report = result["report"]
    fields = ("key", "cap", "diagnosis", "workspace", "rollback_verified", "cleanup_verified",
              "parity", "context_bytes")
    out = {k: result[k] for k in fields}
    out.update(_FLAGS, view=operation, status=report["status"], evidence_bytes=report["evidence_bytes"])
    if operation == "diagnose":
        out.update(events=report["events"], observations=report["observations"],
                   changes=report["changes"], chain=report["chain"])
    elif operation == "frontier":
        out.update(decisions=result["decisions"])
    else:
        out.update(lower_bounds_only=True, simulations=[
            dict(failed_step=d["failed_step"], adaptive_choice=d["chosen"],
                 revision_applied=d["revised"], remaining_calls=d["remaining_calls"],
                 remaining_steps=d["remaining_steps"], remaining_revisions=d["remaining_revisions"],
                 lockout=d["lockout"], alternatives=d["points"]) for d in result["decisions"]])
    return out


def dispatch(operation, key=None, cap=12):
    if operation == "overview":
        return overview()
    if operation == "preflight":
        return preflight()
    if operation in ("diagnose", "frontier", "simulate"):
        return _view(operation, key, cap)
    if operation == "reliability":
        from .recovery_reliability import reliability
        return {**_FLAGS, **reliability()}
    require(operation in ("compare", "evaluate", "report"), "invalid_recovery_command")
    return run(DEV if operation == "compare" else ALL)


def markdown(result):
    lines = ["# Adaptive recovery study", "", f"**{result['verdict']}**", "",
             f"{result['trials']} cold trials and {result['parity_checks']} baseline checks. "
             f"Cleanup verified {result['cleanup_verified']}.", "",
             "| Split | Calls | Adaptive | Shallow | Budget | Index | R01 | Gains | Lost |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name in ("dev", "check"):
        if name not in result["splits"]:
            continue
        for cap, block in result["splits"][name]["by_cap"].items():
            scores = [str(block["methods"][arm]["correct"]) + "/" + str(block["pairs"])
                      for arm in ARMS]
            lines.append(f"| {name} | {cap} | " + " | ".join(scores)
                         + f" | {block['gains']} | {block['lost_correct']} |")
    lines += ["", f"Check gains at 12 calls {result['check_gains_12']}. "
              f"Families {', '.join(result['gain_families']) or 'none'}.",
              "Counts include correct refusals. JSON separates solved requests and abstentions.",
              "Synthetic CPU projects only. Human review required. Planner unchanged."]
    return "\n".join(lines)
