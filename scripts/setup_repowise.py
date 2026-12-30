"""Set up the optional tool. Network access requires --download."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from astra.protocol import AstraError
from astra.repo_install import install
from astra.repo_process import exclusive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true",
                        help="Allow binary wheels to be downloaded from PyPI on first setup")
    args = parser.parse_args()
    try:
        with exclusive() as cpu:
            report = install(download=args.download)
        print(json.dumps(dict(report, admission_cpu_percent=cpu), indent=2))
        return 0
    except (AstraError, OSError) as exc:
        print(json.dumps({"error": exc.code if isinstance(exc, AstraError) else "local_io"}),
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
