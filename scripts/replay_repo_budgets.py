"""Rebuild 8/16/32 KiB contexts from a private, completed micro sample. No provider."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from astra.protocol import AstraError, require
from astra.repo_profiles import replay
from astra.repo_provider import PROJECTS
from astra.repo_sources import load_project
from astra.repo_text import read_text


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("project", choices=PROJECTS)
    cmd.add_argument("sample")
    cmd.add_argument("--sha256", required=True, help="Recorded digest printed beside the sample ID")
    cmd.add_argument("--split", choices=("dev", "check"), required=True)
    args = cmd.parse_args()
    try:
        samples, digest = read_text(args.sample)
        require(args.sha256 == digest, "sample_digest")
        print(json.dumps(replay(load_project(args.project), args.split, samples), indent=2))
        return 0
    except (AstraError, OSError, KeyError, TypeError, ValueError) as exc:
        print(json.dumps({"error": exc.code if isinstance(exc, AstraError) else "invalid_sample"}),
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
