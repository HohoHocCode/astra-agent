"""Read local telemetry after release, printing only cross-checked aggregate metrics."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from astra.live import installation
from astra.live_audit import audit
from astra.protocol import AstraError, require


if __name__ == "__main__":
    try:
        require(len(sys.argv) == 1, "audit_arguments")
        print(json.dumps(audit(installation()[0] / "forge" / "boost_chat"), indent=2))
    except (AstraError, OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        print(json.dumps(dict(error=exc.code if isinstance(exc, AstraError) else "audit_failure")))
        raise SystemExit(1)
