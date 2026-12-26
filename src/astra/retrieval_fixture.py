"""Deterministic, in-memory Python sources. No project files are opened or executed."""
from .protocol import require

SIZES = {"small": 16, "medium": 64, "large": 128}
QUERIES = {
    "R01": ("small", "Locate the function that checks positive quantity and rejects boolean inputs."),
    "R02": ("medium", "Find the Inventory method that reserves stock by sku."),
    "R03": ("small", "Trace the wrong invoice total for multiple units through pricing and quantity validation."),
    "R04": ("medium", "Trace how parcel dispatch uses freight price and rounded weight."),
    "R05": ("large", "Trace an order invoice back to its cart subtotal and line price."),
    "R06": ("medium", "Changing shop line_price: identify its direct callers in cart and invoice."),
    "R07": ("large", "Impact of changing parcel billable_weight on freight pricing and dispatch."),
    "R08": ("small", "Find the negative quantity validation test and the function under test."),
    "R09": ("medium", "Which regression test checks a partial refund and which function issues the refund?"),
    "R10": ("large", "Find the shop pricing definition of line_price for a product, exclude parcel transport."),
    "R11": ("large", "Find where freight price is computed for a parcel, and the shipping test."),
    "R12": ("medium", "Fix it."),
    "R13": ("large", "Locate the function that computes a cart subtotal for entries."),
    "R14": ("medium", "Trace how returning products uses a refund, line price and validation of quantity."),
    "R15": ("large", "Which order and invoice functions depend on cart subtotal? Include its origin."),
    "R16": ("medium", "Identify the stock reservation test for insufficient inventory and its implementation."),
    "R17": ("large", "Which parcel pricing line_price handles kilograms rather than product counts?"),
    "R18": ("small", "Investigate lunar telemetry drift."),
}
DEV = tuple(QUERIES)[:12]
CHECK = tuple(QUERIES)[12:]

_CORE = {
    "shop/validation": """def positive_quantity(quantity):
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        raise ValueError("positive quantity required")
    return quantity
""",
    "shop/pricing": """from .validation import positive_quantity as checked

def line_price(product_price, quantity):
    # A product is priced per unit, including free items.
    return product_price * checked(quantity)
""",
    "shop/cart": """from shop.pricing import line_price

def subtotal(entries):
    return sum(line_price(price, units) for price, units in entries)
""",
    "shop/invoice": """from . import pricing
from .cart import subtotal

def invoice_total(price, units):
    return pricing.line_price(price, units)

def cart_invoice(entries):
    return {"total": subtotal(entries), "currency": "USD"}
""",
    "shop/orders": """import shop.invoice as invoices

def order_invoice(entries, reference):
    return dict(invoices.cart_invoice(entries), reference=reference)
""",
    "shop/returns": """from .pricing import line_price

def issue_refund(price, quantity, fee):
    return max(0, line_price(price, quantity) - fee)
""",
    "shop/stock": """class Inventory:
    def __init__(self, counts):
        self.stock = counts

    def reserve(self, sku, quantity):
        if self.stock.get(sku, 0) < quantity:
            raise ValueError("insufficient inventory")
        self.stock[sku] -= quantity
""",
    "parcel/weights": """def billable_weight(grams):
    # Courier charges for rounded kilograms.
    return (grams + 999) // 1000
""",
    "parcel/pricing": """from parcel.weights import billable_weight

def line_price(grams, rate):
    # Freight price per kilogram for a parcel.
    return billable_weight(grams) * rate
""",
    "parcel/dispatch": """from .pricing import line_price as freight_price

def dispatch(grams, rate):
    return {"freight": freight_price(grams, rate)}
""",
    "tests/test_orders": """from shop.orders import order_invoice

def test_order_invoice():
    assert order_invoice([(4, 2)], "A")["total"] == 8
""",
    "tests/test_invoice": """from shop.invoice import invoice_total

def test_invoice_total():
    assert invoice_total(9, 3) == 27
""",
    "tests/test_validation": """from shop.validation import positive_quantity

def test_negative_quantity():
    try:
        positive_quantity(-1)
    except ValueError:
        return
    assert False
""",
    "tests/test_shipping": """from parcel.pricing import line_price

def test_shipping():
    assert line_price(1001, 4) == 8
""",
    "tests/test_returns": """from shop.returns import issue_refund

def test_partial_refund():
    assert issue_refund(8, 2, 1) == 15
""",
    "tests/test_stock": """from shop.stock import Inventory

def test_insufficient_inventory():
    try:
        Inventory({"a": 0}).reserve("a", 2)
    except ValueError:
        return
    assert False
""",
}


def _catalog(group, noun, count):
    # Repeated business terms and similar definitions provide near matches.
    return "".join(
        f'\ndef {noun}_band_{i}(value):\n'
        f'    """Apply {group} {noun} tier {i} with its local minimum."""\n'
        f'    return max({i}, value * {i+1} // {count})\n'
        for i in range(count))


def snapshot(size):
    require(size in SIZES, "invalid_size")
    files = {(key if key.startswith("tests/") else "src/" + key) + ".py": value
             for key, value in _CORE.items()}
    if size != "small":
        for group in ("ledger", "warehouse", "export", "billing", "catalog", "audit", "support",
                      "reports", "legacy", "promos", "tax", "suppliers", "partners", "preview"):
            for noun in ("order", "invoice", "pricing", "validation", "test", "refund", "stock", "cart"):
                if len(files) == SIZES[size]:
                    break
                files[f"src/{group}/{noun}.py"] = _catalog(group, noun, 18)
        # Force snippet selection even when a relevant definition is in a long file.
        path = "src/shop/pricing.py"
        files[path] += _catalog("wholesale", "discount", 180)
        files["src/legacy_rules/cycle_a.py"] = "from .cycle_b import alias\nvalue = 1\n"
        files["src/legacy_rules/cycle_b.py"] = "from .cycle_a import value\nalias = value\n"
        del files["src/export/test.py"], files["src/billing/test.py"]
    files["pyproject.toml"] = '[project]\nname = "demo-store"\nversion = "1.0"\n'
    return files
