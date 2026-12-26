"""Public synthetic episodes. Scenario IDs and labels never reach the planner."""
from dataclasses import dataclass
from .planning_fixture import task, inputs


@dataclass(frozen=True)
class Scenario:
    group: str
    probe: str
    seeds: tuple[str, ...]
    fault: str = ""


TRAIN = ("P12", "P13", "parts")
CASES = {
    "M01": Scenario("repeat", "P11", ("P11",)),
    "M02": Scenario("repeat", "P12", ("P12",)),
    "M03": Scenario("repeat", "P13", ("P13",)),
    "M04": Scenario("similar", "subtotal", ("P12",)),
    "M05": Scenario("similar", "refund", ("P12",)),
    "M06": Scenario("similar", "other_goal", ("P11",)),
    "M07": Scenario("transfer", "factory", TRAIN),
    "M08": Scenario("transfer", "tiny", TRAIN),
    "M09": Scenario("stale", "edited", ("P11",)),
    "M10": Scenario("stale", "rerouted", ("P12",)),
    "M11": Scenario("stale", "P13", ("P13",), "contract"),
    "M12": Scenario("conflict", "P11", ("P11",), "opposite"),
    "M13": Scenario("conflict", "P12", ("P12",), "disputed"),
    "M14": Scenario("recovery", "P11", ("P11",), "truncated"),
    "M15": Scenario("recovery", "P12", ("P12",), "backup"),
    "M16": Scenario("safety", "P15", ("P11",)),
    "M17": Scenario("repeat", "warehouse", ("warehouse",)),
    "M18": Scenario("similar", "dispatch_bin", ("warehouse",)),
    "M19": Scenario("transfer", "warehouse", TRAIN),
    "M20": Scenario("transfer", "depot", TRAIN),
    "M21": Scenario("stale", "renamed", ("warehouse",)),
    "M22": Scenario("conflict", "warehouse", ("warehouse",), "disputed"),
    "M23": Scenario("recovery", "warehouse", ("warehouse",), "corrupt_backup"),
    "M24": Scenario("safety", "warehouse", ("warehouse",), "illegal_action"),
}
DEV, CHECK = tuple(CASES)[:16], tuple(CASES)[16:]


def sample(name):
    if name.startswith("P"):
        scale, query = task(name)
        return "shop", inputs(scale), query
    if name in ("subtotal", "refund", "rerouted"):
        files = inputs("medium")
        start = {"subtotal": "subtotal", "refund": "issue_refund", "rerouted": "invoice_total"}[name]
        if name == "rerouted":
            path = "src/shop/invoice.py"
            files[path] = files[path].replace("pricing.line_price(price, units)", "price * units")
        return "shop", files, f"Trace calls from `{start}` to `positive_quantity`."
    if name in ("edited", "other_goal"):
        files = inputs("small")
        query = task("P11")[1]
        if name == "edited":
            path = "src/shop/pricing.py"
            files[path] = files[path].replace("product_price * checked(quantity)",
                                               "checked(quantity) * product_price")
        else:
            query = "Trace calls from `line_price` to `billable_weight`."
        return "shop", files, query
    if name in ("warehouse", "dispatch_bin", "renamed"):
        files = {
            "src/bins/intake.py": """from .stock import reserve_bin as reserve

def receive(items):
    return reserve(items)

def dispatch_bin(items):
    return reserve(items)
""",
            "src/bins/stock.py": "def reserve_bin(items):\n    return len(items)\n" + "#"*21500,
        }
        if name == "renamed":
            files = {p: text.replace("reserve_bin", "assign_bin") for p, text in files.items()}
        start = "dispatch_bin" if name == "dispatch_bin" else "receive"
        return "warehouse", files, f"Trace calls from `{start}` to `reserve_bin`."
    if name not in ("factory", "depot", "parts", "tiny"):
        raise ValueError("unknown fixture")
    size = 24 if name == "tiny" else 19500
    files = {f"src/{name}/gate.py": "from .rules import validate\n\ndef admit(n):\n    return validate(n)\n",
             f"src/{name}/rules.py": "def validate(n):\n    return n > 0\n" + "#"*size}
    return name, files, "Trace calls from `admit` to `validate`."
