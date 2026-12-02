"""Run the independent exhaustive small-graph path oracle and print its counts."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from path_oracle import audit_generated


if __name__ == "__main__":
    print(json.dumps(audit_generated(), indent=2, sort_keys=True))
