"""Replay the tour from any working directory; write nothing by default."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    ("handled second read", "run", "track", ["--fail-at", "read#2"], "returned"),
    ("unprotected second read", "run", "leak", ["--fail-at", "read#2"], "fault"),
    ("conflicting owners", "verify", "join", [], False),
    ("nested consume failure", "run", "nested", ["--fail-at", "archive#1:Full"], "returned"),
    ("two back edges", "run", "loop", ["--choices", "110"], "returned"),
]


def tour():
    for name, cmd, sample, flags, expected in CASES:
        argv = [sys.executable, str(ROOT / "ledger.py"), cmd, str(ROOT / "examples" / (sample + ".asm")), *flags]
        result = subprocess.run(argv, capture_output=True, text=True)
        obj = json.loads(result.stdout)
        if cmd == "verify":
            assert obj["accepted"] == expected and obj["diagnostic"]["code"] == "join"
            print(name, json.dumps(obj["diagnostic"], ensure_ascii=False))
        else:
            assert obj["status"] == expected
            print(f"{name}: {obj['status']} | {obj['reason']} | releases={obj['releases']}")
            for s in obj["trace"]:
                print(f"  {s['pc']:2d}  {' '.join(map(str,s['op'])):<20} {s['slots']}", end="")
                if "raised" in s:
                    print(f"  raised {s['raised']} → {s.get('handler', 'exit')}", end="")
                print()


if __name__ == "__main__":
    tour()
