"""Exercise the independent review's fixtures through the real CLI."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def execute(*args, status=0):
    run = subprocess.run([sys.executable, "-B", str(ROOT / "grove.py"), *map(str, args)],
                         capture_output=True, text=True)
    if run.returncode != status:
        raise RuntimeError(f"unexpected status {run.returncode}: {run.stderr}")
    if status:
        assert not run.stdout
        return {"status": run.returncode, "stderr": run.stderr.strip()}
    return json.loads(run.stdout)


def main():
    with tempfile.TemporaryDirectory() as temp:
        pair_file = Path(temp) / "pair.json"
        report_file = Path(temp) / "report.json"
        base = json.loads((ROOT / "examples/sparse-rank18.json").read_text())
        out = {}
        for label in ("sparse-equivalent", "leaf-difference", "wide-exception"):
            case = copy.deepcopy(base)
            if label == "leaf-difference":
                case["right"]["final"].append("Y")
            elif label == "wide-exception":
                case["left"]["rules"].append(["wide", ["A", "B"] * 9, "A"])
            pair_file.write_text(json.dumps(case))
            report = execute("compare", pair_file)
            report_file.write_text(json.dumps(report))
            verified = execute("replay", pair_file, report_file)
            if label == "sparse-equivalent":
                assert verified["verified"] == "language equivalence" and verified["double_trap_reachable"]
                out["compare-budget-exhausted"] = execute("compare", pair_file, "--budget", 1, status=3)
                out["replay-budget-exhausted"] = execute("replay", pair_file, report_file, "--budget", 1, status=3)
            else:
                expected = (1, "right") if label == "leaf-difference" else (19, "left")
                assert (verified["node_count"], verified["accepted_by"]) == expected
            out[label] = {"compare": report, "replay": verified}
        example = ROOT / "examples"
        out["split-leaves"] = execute("replay", example / "shared-leaves.json", example / "split-leaves-report.json")
        assert out["split-leaves"]["distinct_subtrees"] == 2
        print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
