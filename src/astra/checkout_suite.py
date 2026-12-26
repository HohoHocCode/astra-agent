"""Trusted checkout templates and isolated test entry point. No fixture imports from disk."""
import ast
import json
import sys
from types import ModuleType

PRICE = "src/pricing.py"
INVOICE = "src/invoice.py"
VALIDATION = "src/validation.py"
FORMAT = "src/formatting.py"
PAIR = (PRICE, INVOICE)
TRIPLE = (*PAIR, VALIDATION)
TARGETS = {"quantity": PAIR, "validated_quantity": TRIPLE}
CHECKS = ("syntax", "unit", "integration", "regression")

LEGACY_PRICE = """from validation import require_price

def calculate_total(unit_price):
    require_price(unit_price)
    return unit_price
"""
NEW_PRICE = """from validation import require_price

def calculate_total(unit_price, quantity):
    require_price(unit_price)
    return unit_price * quantity
"""
BAD_PRICE = NEW_PRICE.replace("unit_price * quantity", "(unit_price or 1) * quantity")
STRICT_PRICE = """from validation import require_price, require_quantity

def calculate_total(unit_price, quantity):
    require_price(unit_price)
    require_quantity(quantity)
    return unit_price * quantity
"""
LEGACY_INVOICE = """from pricing import calculate_total

def invoice_total(unit_price, quantity):
    return calculate_total(unit_price)
"""
NEW_INVOICE = LEGACY_INVOICE.replace("calculate_total(unit_price)",
                                     "calculate_total(unit_price, quantity)")
LEGACY_VALIDATION = """def require_price(value):
    if value < 0:
        raise ValueError("negative price")
"""
NEW_VALIDATION = LEGACY_VALIDATION + """
def require_quantity(value):
    if type(value) is not int or value < 0:
        raise ValueError("invalid quantity")
"""
SOURCE = {
    PRICE: LEGACY_PRICE, INVOICE: LEGACY_INVOICE, VALIDATION: LEGACY_VALIDATION,
    FORMAT: 'def format_amount(amount):\n    return f"{amount} credits"\n',
}
EDITS = {
    PRICE: {"multiply": NEW_PRICE, "minimum_price": BAD_PRICE, "validated": STRICT_PRICE},
    INVOICE: {"forward_quantity": NEW_INVOICE},
    VALIDATION: {"check_quantity": NEW_VALIDATION},
}

UNIT = """from pricing import calculate_total

def test_three():
    assert calculate_total(7, 3) == 21

def test_empty():
    assert calculate_total(17, 0) == 0
"""
STRICT = """
def test_negative():
    try:
        calculate_total(10, -1)
    except ValueError:
        return
    raise AssertionError

def test_boolean():
    try:
        calculate_total(10, True)
    except ValueError:
        return
    raise AssertionError
"""
INTEGRATION = """from invoice import invoice_total
from formatting import format_amount

def test_many():
    assert invoice_total(11, 4) == 44

def test_print():
    assert format_amount(invoice_total(25, 2)) == "50 credits"

def test_empty_cart():
    assert invoice_total(15, 0) == 0
"""
REGRESSION = """from invoice import invoice_total
from formatting import format_amount

def test_free():
    assert invoice_total(0, 1) == 0

def test_one():
    assert invoice_total(12, 1) == 12

def test_invalid_price():
    try:
        invoice_total(-1, 1)
    except ValueError:
        return
    raise AssertionError

def test_format():
    assert format_amount(3) == "3 credits"
"""


def suites(objective):
    return {"unit": UNIT + (STRICT if objective == "validated_quantity" else ""),
            "integration": INTEGRATION, "regression": REGRESSION}


def manifest(objective):
    return {
        **SOURCE,
        **{f"tests/test_{name}.py": body for name, body in suites(objective).items()},
        "README.md": "Checkout supports single items. Task: " + objective + "\n",
        "project.toml": '[project]\nname = "checkout"\n',
    }


def _trusted(source):
    if type(source) is not dict or source.keys() != SOURCE.keys():
        raise ValueError
    trusted = {}
    for path, original in SOURCE.items():
        for template in (original, *EDITS.get(path, {}).values()):
            if source[path] == template:
                trusted[path] = template
                break
        else:
            raise ValueError
    return trusted


def grade(objective, source):
    """Run package literals in the fixed child, never instructions from the worker."""
    if objective not in TARGETS:
        raise ValueError
    templates = _trusted(source)
    parsed = sum(isinstance(ast.parse(body), ast.Module) for body in templates.values())
    report = {"syntax": {"passed": parsed, "total": len(templates)}}
    for path in (VALIDATION, FORMAT, PRICE, INVOICE):
        name = path[4:-3]
        module = ModuleType(name)
        sys.modules[name] = module
        try:
            exec(templates[path], module.__dict__)
        except ImportError:
            # A partial interface migration must fail the dependent checks.
            pass
    for name, program in suites(objective).items():
        space = {}
        total = sum(isinstance(node, ast.FunctionDef) for node in ast.parse(program).body)
        passed = 0
        try:
            exec(program, space)
        except ImportError:
            pass
        else:
            for symbol, test in space.items():
                if symbol.startswith("test_"):
                    try:
                        test()
                    except (AssertionError, TypeError, ValueError):
                        continue
                    passed += 1
        report[name] = {"passed": passed, "total": total}
    return report


if __name__ == "__main__":
    packet = json.loads(sys.stdin.buffer.read(262145))
    result = grade(packet["objective"], packet["source"])
    print(json.dumps(result))
    sys.exit(0 if all(r["passed"] == r["total"] for r in result.values()) else 3)
