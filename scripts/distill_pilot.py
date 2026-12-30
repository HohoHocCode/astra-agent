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
from astra.repo_text import save_text


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--case", choices=PROBES, action="append")
    cmd.add_argument("--save-text", action="store_true")
    args = cmd.parse_args()
    try:
        samples = {} if args.save_text else None
        with exclusive():
            results = [probe(key, samples) for key in (args.case or PROBES)]
        meta = save_text(samples) if samples is not None else None
        print(json.dumps({"measure": "utf8_bytes", "token_estimate": "ceil(bytes/4)",
                          "model_requests": 0, "hooks": False, "results": results,
                          "text": meta}, indent=2))
        return 0
    except (AstraError, OSError, UnicodeError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"error": exc.code if isinstance(exc, AstraError) else "local_io"}),
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
