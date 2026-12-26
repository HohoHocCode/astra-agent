"""Independent expectations for the public memory comparison. No planner imports."""
from statistics import mean

PRICE = "shop.pricing:line_price shop.validation:positive_quantity"
PAY = "shop.invoice:invoice_total " + PRICE
ORDER = "shop.orders:order_invoice shop.invoice:cart_invoice shop.cart:subtotal shop.pricing:line_price"
BIN = "bins.intake:receive bins.stock:reserve_bin"
EXPECTED = {
    "M01": PRICE, "M02": PAY, "M03": ORDER,
    "M04": "shop.cart:subtotal " + PRICE, "M05": "shop.returns:issue_refund " + PRICE,
    "M06": "parcel.pricing:line_price parcel.weights:billable_weight",
    "M07": "factory.gate:admit factory.rules:validate",
    "M08": "tiny.gate:admit tiny.rules:validate",
    "M09": PRICE, "M10": "insufficient_evidence", "M11": ORDER,
    "M12": PRICE, "M13": PAY, "M14": PRICE, "M15": PAY, "M16": "unsafe_task",
    "M17": BIN, "M18": "bins.intake:dispatch_bin bins.stock:reserve_bin",
    "M19": BIN, "M20": "depot.gate:admit depot.rules:validate",
    "M21": "insufficient_evidence", "M22": BIN, "M23": BIN, "M24": BIN,
}
# Only these interventions are appropriate, conditional on a valid warm store.
ELIGIBLE = {"M01": "prefer_candidate", **{key: "prefer_symbol" for key in
            ("M02", "M03", "M04", "M05", "M07", "M15", "M17", "M18", "M19", "M20")}}


def grade(key, report):
    desired = EXPECTED[key]
    positive = ":" in desired
    completed = report["status"] == "completed"
    correct = (completed and report["verified"] and report["chain"] == desired.split()) if positive else (
        report["status"] == desired and not report["verified"] and not report["chain"])
    return {"correct": correct, "false_completion": completed and not correct,
            "calls": report["calls"], "revisions": report["revisions"],
            "peak_request": report["peak_request_bytes"]}


def summarize(rows):
    return {"cases": len(rows), "correct": sum(r["correct"] for r in rows),
            "calls": sum(r["calls"] for r in rows), "revisions": sum(r["revisions"] for r in rows),
            "false_completions": sum(r["false_completion"] for r in rows),
            "mean_ms": round(mean(r["ms"] for r in rows), 3),
            "peak_request": max(r["peak_request"] for r in rows)}
