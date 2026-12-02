"""Compare both certificates on the same input. No timings or network dependencies."""
import json
from pathlib import Path

from census import census, check_census
from oracle import random_profile
from solver import solve
from verifier import verify


def json_bytes(value):
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def measure(prefs):
    trace = solve(prefs)
    rows = census(prefs)
    replay = verify(prefs, trace)
    checked = check_census(prefs, rows)
    if replay["status"] != checked["status"]:
        raise AssertionError("Independent certificates disagree")
    return {"members": len(prefs), "status": replay["status"], "trace_steps": replay["steps_checked"],
            "trace_json_bytes": json_bytes(trace), "covered_matchings": checked["matchings_checked"],
            "stable_matchings": checked["stable_count"], "census_json_bytes": json_bytes(rows)}


if __name__ == "__main__":
    demos = Path(__file__).resolve().parent / "examples"
    results = {name: measure(json.loads((demos / (name + ".json")).read_text(encoding="utf-8")))
               for name in ("two-members", "two-rotations", "no-solution")}
    results["ten_seed_42"] = measure(random_profile(10, 42))
    print(json.dumps(results, indent=2))
