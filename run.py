"""Source-tree entry point. Example: python -I -B -S run.py demo."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Astra — CPU-only tools")
    parser.add_argument("action", choices=("doctor", "demo", "agent", "test"))
    args = parser.parse_args()
    if args.action == "test":
        import unittest
        suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
        if not suite.countTestCases():
            raise SystemExit("No tests found.")
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1

    from astra.diagnostics import dry_run, snapshot
    from astra.protocol import AstraError
    try:
        if args.action == "doctor":
            report = dry_run(snapshot())
        elif args.action == "agent":
            from astra.scenario import run_scenario
            report = run_scenario()
        else:
            from astra.demo import run_demo
            report = run_demo()
        print(json.dumps(report, indent=2))
        return 0
    except AstraError as error:
        print(f"Protocol check failed ({error.code})", file=sys.stderr)
        return 1
    except OSError:
        print("Local OS operation failed.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
