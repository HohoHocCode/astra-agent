"""Controller-only Distill pilot. No arbitrary argument or file passthrough."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from astra.protocol import AstraError
from astra.repo_distill import PROBES, probe
from astra.repo_process import exclusive


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--case", choices=PROBES, action="append")
    args = cmd.parse_args()
    try:
        with exclusive():
            results = [probe(key) for key in (args.case or PROBES)]
        print(json.dumps({"measure": "utf8_bytes", "token_estimate": "ceil(bytes/4)",
                          "model_requests": 0, "hooks": False, "results": results}, indent=2))
        return 0
    except (AstraError, OSError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"error": exc.code if isinstance(exc, AstraError) else "local_io"}),
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
