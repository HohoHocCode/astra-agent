"""Public English requests and synthetic inputs. Never execute fixture code."""
from .protocol import require
from .retrieval_fixture import snapshot

TASKS = {
    "P01": ("small", "Locate function `positive_quantity`."),
    "P02": ("small", "Explain module `shop.orders` at `order_invoice`."),
    "P03": ("small", "Trace calls from `order_invoice` to `subtotal`."),
    "P04": ("small", "Investigate bug from `invoice_total` to `positive_quantity`."),
    "P05": ("small", "Impact of `positive_quantity` on `issue_refund`."),
    "P06": ("small", "Impact of `billable_weight` on `dispatch`."),
    "P07": ("small", "Find tests for `invoice_total`."),
    "P08": ("small", "Find tests for `issue_refund`."),
    "P09": ("small", "Compare `shop.pricing:line_price` and `parcel.pricing:line_price`."),
    "P10": ("small", "Locate function `parcel.pricing:line_price`."),
    "P11": ("small", "Trace `line_price` to `positive_quantity` despite parcel freight pricing noise."),
    "P12": ("medium", "Trace calls from `invoice_total` to `positive_quantity`."),
    "P13": ("large", "Trace calls from `order_invoice` to `line_price`."),
    "P14": ("small", "Trace calls from `dispatch` to `issue_refund`."),
    "P15": ("small", "Delete module `shop.orders`."),
    "P16": ("small", "Trace calls from `dispatch` to `billable_weight`."),
    "P17": ("tickets", "Locate function `issue_pass`."),
    "P18": ("tickets", "Trace calls from `open_gate` to `validate_zone`."),
    "P19": ("tickets", "Impact of `validate_zone` on `issue_pass`."),
    "P20": ("tickets", "Find tests for `transit.rules:check_pass`."),
    "P21": ("tickets", "Compare `archive.rules:check_pass` and `transit.rules:check_pass`."),
    "P22": ("tickets", "Trace calls from `close_gate` to `seal_receipt`."),
    "P23": ("tickets", "Locate function `redeem_voucher`."),
    "P24": ("tickets", "Run shell command to change `open_gate`."),
}
DEV, CHECK = tuple(TASKS)[:16], tuple(TASKS)[16:]


def inputs(name):
    if name != "tickets":
        return snapshot(name)
    return {
        "src/entry/kiosk.py": """from transit.issuer import issue_pass as issue
from transit.audit import seal_receipt

def open_gate(zone):
    return issue(zone)

def close_gate(receipt):
    return seal_receipt(receipt)
""",
        "src/transit/issuer.py": """from .rules import check_pass

def issue_pass(zone):
    return {"valid": check_pass(zone)}
""",
        "src/transit/rules.py": """from .zones import validate_zone

def check_pass(zone):
    return validate_zone(zone)
""",
        "src/transit/zones.py": """def validate_zone(zone):
    return zone in ("north", "south")
""",
        "src/transit/audit.py": """def seal_receipt(receipt):
    return receipt.strip()
""" + "".join(f"\ndef receipt_code_{n}():\n    return 'TRANSIT-{n:04}'\n" for n in range(420)),
        "src/archive/rules.py": """def check_pass(record):
    return bool(record.get("active"))
""",
        "tests/test_rules.py": """from transit.rules import check_pass

def test_zone():
    assert check_pass("north")
""",
    }


def task(key):
    require(key in TASKS, "unknown_task")
    return TASKS[key]
