"""Fixed test program for the disposable calculator. No project imports or arguments."""
import json
import sys

ORIGINAL = b"def combine(a, b):\n    return a - b\n"
ADDITION = b"def combine(a, b):\n    return a + b\n"
PRODUCT = b"def combine(a, b):\n    return a * b\n"
TEMPLATES = (ORIGINAL, ADDITION, PRODUCT)
CASES = ((2, 3, 5), (5, 0, 5), (-1, 1, 0), (0, 0, 0))


def main() -> int:
    snapshot = sys.stdin.buffer.read(129)
    for trusted in TEMPLATES:
        if snapshot == trusted:
            # Execute the matching package literal only. Never run input or reopen a path.
            namespace = {"__builtins__": {}}
            exec(trusted, namespace)
            passed = sum(namespace["combine"](a, b) == expected for a, b, expected in CASES)
            print(json.dumps({"passed": passed, "total": len(CASES)}))
            return 0 if passed == len(CASES) else 3
    return 2


if __name__ == "__main__":
    sys.exit(main())
