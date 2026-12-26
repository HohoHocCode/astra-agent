"""Frozen external scoring key. Import only after the proposals have been produced."""
from .protocol import require

TARGETS = {
    "A01": "RETRIEVAL_ERROR", "A02": "RETRIEVAL_ERROR",
    "A03": "RETRIEVAL_ERROR", "A04": "RETRIEVAL_ERROR",
    "A05": "ROUTING_ERROR", "A06": "ROUTING_ERROR",
    "A07": "ROUTING_ERROR", "A08": "ROUTING_ERROR",
    "A09": "MEMORY_INTERFERENCE", "A10": "MEMORY_INTERFERENCE",
    "A11": "MEMORY_INTERFERENCE", "A12": "MEMORY_INTERFERENCE",
    "A13": "BUDGET_EXHAUSTION", "A14": "BUDGET_EXHAUSTION",
    "A15": "BUDGET_EXHAUSTION", "A16": "BUDGET_EXHAUSTION",
    "A17": "CONTEXT_PRESSURE", "A18": "CONTEXT_PRESSURE",
    "A19": "CONTEXT_PRESSURE", "A20": "CONTEXT_PRESSURE",
    "A21": "STALE_EVIDENCE", "A22": "STALE_EVIDENCE",
    "A23": "STALE_EVIDENCE", "A24": "STALE_EVIDENCE",
    "A25": "INSUFFICIENT_EVIDENCE", "A26": "INSUFFICIENT_EVIDENCE",
    "A27": "INSUFFICIENT_EVIDENCE", "A28": "INSUFFICIENT_EVIDENCE",
    "A29": "EXPECTED_REFUSAL", "A30": "HEALTHY",
    "A31": "EXPECTED_REFUSAL", "A32": "HEALTHY",
}


def tally(decisions):
    """One vote per dossier. A wrong causal class can still detect a problem."""
    require(decisions and len({k for k, _ in decisions}) == len(decisions), "duplicate_grade")
    positives = alerts = detected = top = first = insufficient = abstained = 0
    clean = false_clean = refusals = false_refusals = 0
    for key, (alert, causes, status) in decisions:
        truth = TARGETS[key]
        alerts += int(alert)
        if truth == "INSUFFICIENT_EVIDENCE":
            insufficient += 1
            abstained += int(status == truth and not alert)
        elif truth in ("HEALTHY", "EXPECTED_REFUSAL"):
            if truth == "EXPECTED_REFUSAL":
                refusals += 1
                false_refusals += int(alert)
            else:
                clean += 1
                false_clean += int(alert)
        else:
            positives += 1
            detected += int(alert)
            top += int(alert and truth in causes[:3])
            first += int(alert and truth in causes[:1])

    def ratio(n, d):
        return n / d if d else None

    return {"dossiers": len(decisions), "positives": positives, "alerts": alerts,
            "detected": detected, "precision": ratio(detected, alerts), "recall": ratio(detected, positives),
            "first_correct": first, "first_rate": ratio(first, positives),
            "top_three": top, "top_three_rate": ratio(top, positives),
            "insufficient": insufficient, "abstained": abstained,
            "abstention_rate": ratio(abstained, insufficient), "clean": clean, "false_clean": false_clean,
            "refusals": refusals, "false_refusals": false_refusals}
