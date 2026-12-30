"""Deterministic, non-executed Python samples for read-only repository analysis."""

from .repo_provider import SYNTHETIC, project_from_files

DOMAINS = (("orchard", "pear"), ("dock", "pallet"), ("museum", "vase"), ("station", "parcel"))


def sample_files():
    files = {}
    for area, item in DOMAINS:
        root = f"src/{area}/"
        files[root + "rules.py"] = (
            f"def validate_{item}(units):\n"
            "    return type(units) is int and units >= 1\n"
            "\ndef label(code):\n"
            f"    return '{area}:' + str(code)\n")
        files[root + "intake.py"] = (
            f"from {area}.rules import validate_{item}\n\n"
            f"def accept_{item}(units):\n"
            f"    return validate_{item}(units)\n")
        files[root + "calendar.py"] = (
            f"from {area}.intake import accept_{item}\n\n"
            f"def schedule_{item}(units):\n"
            f"    return 'ready' if accept_{item}(units) else 'reject'\n")
        files[root + "receipt.py"] = (
            f"from {area}.calendar import schedule_{item}\n"
            f"from {area}.rules import label\n\n"
            f"def issue_{item}(units):\n"
            f"    return label(schedule_{item}(units))\n")
        files[root + "archive.py"] = (
            f"def recorded_{item}(reference):\n"
            f"    return 'old {area} label: ' + str(reference)\n")
        files[f"tests/test_{area}.py"] = (
            f"from {area}.calendar import schedule_{item}\n\n"
            f"def test_{item}_zero():\n"
            f"    assert schedule_{item}(0) == 'reject'\n")
    return files


def fixture():
    return project_from_files(SYNTHETIC, sample_files())
