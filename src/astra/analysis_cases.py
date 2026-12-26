"""S211–S245 exercise only development histories on a CPU."""
from dataclasses import replace

from .analysis_evidence import collect
from .analysis_fixture import inputs
from .cause_analysis import harm, index_rows
from .improvement_proposal import validate
from .protocol import AstraError, require
from .self_analysis import markdown, review

NAMES = (
    "redacted", "two_caps", "masked", "independent_days", "duplicates",
    "recoverable", "limit_seen", "budget_stop", "correct_refusal", "no_path",
    "one_origin", "two_origins", "recurrence", "under_supported", "drift",
    "rank_gap", "rank_tie", "observed_interference", "cap_control", "scope_control",
    "traced_proposal", "hypotheses", "reject_tampering", "no_clean_change", "stable_id",
    "prioritize_loss", "cost_at_equal_success", "frozen_limits", "acceptance", "rollback",
    "empty_history", "ambiguous_data", "failed_pair", "no_auto_apply", "human_review",
)
KEYS = (
    "A01 A13 A09 A21 A01 A09 A17 A14 A29 A25 A05 A05 A01 A26 A21 A01 A05 A10 "
    "A13 A18 A02 A06 A09 A30 A02 A01 A06 A09 A17 A14 A30 A25 A25 A21 A09"
).split()


def _rejected(fn):
    try:
        fn()
    except AstraError:
        return True
    return False


def bench_row(key):
    n = int(key[1:])
    require(211 <= n <= 245, "unknown_task")
    name, dossier = NAMES[n-211], KEYS[n-211]
    count = 1 if n <= 221 or n == 243 else 2 if n == 222 else 3
    rows = [r for i in range(count) for r in collect(*inputs(dossier, i))]
    first, second, relaxed = rows[:3]
    result = review(rows)
    proposals, patterns = result["proposals"], result["patterns"]
    refs = {r.ref for r in rows}

    def edit():
        return validate({**proposals[0], "executable": True}, patterns[0])

    checks = {
        211: lambda: first.public()["schema"] == "astra.analysis.v1"
                     and not set(first.public()) & {"query", "files", "target", "dossier"},
        212: lambda: first.cap == 4 and relaxed.cap == 12 and first.snapshot == relaxed.snapshot,
        213: lambda: first.hybrid.applied and first.masked.verified and not first.masked.applied,
        214: lambda: first.snapshot != second.snapshot and first.day == 1 and second.day == 7,
        215: lambda: len(index_rows(rows + rows)) == 4,
        216: lambda: relaxed.hybrid.recovered and "RECOVERY_OVERHEAD" in result["symptoms"],
        217: lambda: first.overflow and first.symbol.verified and first.scope_witness.revisions == 1,
        218: lambda: first.hybrid.status == "budget_exhausted" and relaxed.hybrid.verified,
        219: lambda: result["status"] == "EXPECTED_REFUSAL" and not first.quality.calls,
        220: lambda: not first.hybrid.verified and result["status"] == "INSUFFICIENT_EVIDENCE",
        221: lambda: not proposals and patterns[0]["tasks"] == 1,
        222: lambda: not proposals and patterns[0]["projects"] == 2,
        223: lambda: patterns[0]["occurrences"] == 6 and patterns[0]["tasks"] == 3,
        224: lambda: not proposals and result["next_check"] and patterns[0]["tasks"] == 2,
        225: lambda: result["causes"] == ["STALE_EVIDENCE"] and not second.hybrid.applied,
        226: lambda: first.ranking == "ranked" and result["causes"] == ["RETRIEVAL_ERROR"],
        227: lambda: first.ranking == "tied" and result["causes"] == ["ROUTING_ERROR"],
        228: lambda: result["causes"] == ["MEMORY_INTERFERENCE"] and not second.quality.applied,
        229: lambda: patterns[0]["comparison"] == "cap_12" and len(patterns[0]["paired_links"]) == 6,
        230: lambda: patterns[0]["comparison"] == "symbol" and patterns[0]["losses"] == 3,
        231: lambda: validate(proposals[0], patterns[0]) and set(proposals[0]["evidence"]) <= refs,
        232: lambda: proposals[0]["hypothesis"] != proposals[0]["alternative"]
                     and proposals[0]["counter_evidence"],
        233: lambda: _rejected(edit),
        234: lambda: result["status"] == "HEALTHY" and not proposals,
        235: lambda: proposals and review(rows[::-1])["proposals"] == proposals,
        236: lambda: [p["priority"] for p in proposals] == ["P1", "P2"],
        237: lambda: proposals[1]["wasted_calls"] == 6 and proposals[1]["losses"] == 0,
        238: lambda: proposals[0]["experiment"]["limits"]["calls"] == 4
                     and proposals[0]["experiment"]["limits"]["job_mib"] == 200,
        239: lambda: proposals[0]["experiment"]["accept"]["maximum_lost_correct"] == 0,
        240: lambda: proposals[0]["experiment"]["rollback"] and proposals[0]["reversible"],
        241: lambda: _rejected(lambda: review([])),
        242: lambda: not proposals and result["next_check"],
        243: lambda: harm(replace(first.hybrid, calls=1), first.hybrid) == (0, 0),
        244: lambda: proposals and all(not p["executable"] and p["review_required"] for p in proposals),
        245: lambda: "Human review required" in markdown({"dossiers": 1, "proposals": len(proposals),
                                                         "results": [dict(result, dossier=dossier)]}),
    }
    require(checks[n](), "analysis_regression")
    return {"kind": "analysis", "steps": None, "calls": None, "peak_request_bytes": None,
            "statuses": [name], "outcome": name, "private_store": False, "cleanup_verified": True,
            "decision": result["status"], "proposals": len(proposals), "automatic_changes": 0}
