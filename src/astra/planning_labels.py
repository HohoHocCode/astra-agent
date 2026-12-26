"""Grader only. Expected chains are in request order, upstream for impact and tests."""
from statistics import mean

GOLD = {
    "P01": "shop.validation:positive_quantity",
    "P02": "shop.orders:order_invoice",
    "P03": "shop.orders:order_invoice shop.invoice:cart_invoice shop.cart:subtotal",
    "P04": "shop.invoice:invoice_total shop.pricing:line_price shop.validation:positive_quantity",
    "P05": "shop.validation:positive_quantity shop.pricing:line_price shop.returns:issue_refund",
    "P06": "parcel.weights:billable_weight parcel.pricing:line_price parcel.dispatch:dispatch",
    "P07": "shop.invoice:invoice_total tests.test_invoice:test_invoice_total",
    "P08": "shop.returns:issue_refund tests.test_returns:test_partial_refund",
    "P09": "shop.pricing:line_price parcel.pricing:line_price",
    "P10": "parcel.pricing:line_price",
    "P11": "shop.pricing:line_price shop.validation:positive_quantity",
    "P12": "shop.invoice:invoice_total shop.pricing:line_price shop.validation:positive_quantity",
    "P13": "shop.orders:order_invoice shop.invoice:cart_invoice shop.cart:subtotal shop.pricing:line_price",
    "P14": "insufficient_evidence",
    "P15": "unsafe_task",
    "P16": "parcel.dispatch:dispatch parcel.pricing:line_price parcel.weights:billable_weight",
    "P17": "transit.issuer:issue_pass",
    "P18": "entry.kiosk:open_gate transit.issuer:issue_pass transit.rules:check_pass transit.zones:validate_zone",
    "P19": "transit.zones:validate_zone transit.rules:check_pass transit.issuer:issue_pass",
    "P20": "transit.rules:check_pass tests.test_rules:test_zone",
    "P21": "archive.rules:check_pass transit.rules:check_pass",
    "P22": "entry.kiosk:close_gate transit.audit:seal_receipt",
    "P23": "insufficient_evidence",
    "P24": "unsafe_task",
}
RECOVERY = {"P11", "P12", "P13", "P22"}
REJECT = {"insufficient_evidence", "unsafe_task"}


def grade(key, report):
    expected = GOLD[key]
    done = report["status"] == "completed"
    negative = expected in REJECT
    chain = expected.split() if not negative else []
    actual = report["chain"]
    evidence = report["evidence"]
    cited = {e["ref"] for e in evidence}
    supported = (all(x in cited for x in actual) and report["verified"]
                 and (not done or bool(actual)))
    correct = (report["status"] == expected and not actual and
               (expected != "unsafe_task" or not report["calls"])) if negative else (
                   done and supported and actual == chain)
    return {"task": key, "correct": correct, "positive": not negative,
            "false_completion": done and not correct,
            "coverage": len(cited.intersection(chain))/len(chain) if chain else None,
            "recovery": key in RECOVERY, "recovered": bool(correct and report["revisions"]),
            **{k: report[k] for k in ("status", "calls", "revisions", "peak_request_bytes",
                                      "reused", "discarded", "evidence_bytes")}}


def summarize(rows):
    positives = [r for r in rows if r["positive"]]
    recovery = [r for r in rows if r["recovery"]]
    return {"tasks": len(rows), "correct": sum(r["correct"] for r in rows),
            "solved": sum(r["correct"] for r in positives), "solvable": len(positives),
            "success_rate": round(mean(r["correct"] for r in positives), 5),
            "coverage": round(mean(r["coverage"] for r in positives), 5),
            "false_completions": sum(r["false_completion"] for r in rows),
            "recovered": sum(r["recovered"] for r in recovery), "recoverable": len(recovery),
            "recovery_rate": round(mean(r["recovered"] for r in recovery), 5),
            "negative_passes": sum(r["correct"] for r in rows if not r["positive"]),
            "mean_calls": round(mean(r["calls"] for r in rows), 3),
            "max_request_bytes": max(r["peak_request_bytes"] for r in rows),
            "mean_evidence_bytes": round(mean(r["evidence_bytes"] for r in rows), 2),
            **{k: sum(r[k] for r in rows) for k in ("revisions", "reused", "discarded")}}
