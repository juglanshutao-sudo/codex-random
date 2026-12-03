"""Recreate independent reviewer's one-world case and a four-world boundary."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def invoke(*args):
    process = subprocess.run([sys.executable, "-B", "clock.py", *map(str, args)], cwd=ROOT,
                             capture_output=True, text=True)
    return process.returncode, process.stdout, process.stderr


def trial(baseline=False):
    controls = list("ABCDE")
    raw = {"name": "reviewer-one-world", "horizon": 15, "controls": controls, "links": [],
           "rules": [{"id": f"at_zero_{c}", "from": "Z", "to": c, "min": 0, "max": 0} for c in controls]}
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "case.json"
        policy = Path(tmp) / "policy.json"
        path.write_text(json.dumps(raw))
        code, _, err = invoke("check", path, "--schedule-budget", "1048576", "--out", policy)
        assert code == 0, err
        assert json.loads(policy.read_text())["status"] == "CONTROLLABLE"
        rc, single, err = invoke("replay", path, policy, "--durations", "{}")
        assert rc == 0, err
        all_rc, all_runs, all_err = invoke("replay", path, policy, "--all")
        result = {"network": raw, "synthesis_slots": 1048576, "worlds": 1, "ticks_per_world": 16,
                  "single_verified": json.loads(single)["verified"], "all_exit": all_rc,
                  "all_error": all_err.strip(), "outputs_identical": single == all_runs}
        if baseline:
            assert all_rc == 2 and "search slots" in all_err
            print(json.dumps(result, indent=2))
            return
        assert all_rc == 0 and single == all_runs, result
        result["all_run"] = json.loads(all_runs)
        other = ROOT/"examples/simultaneous.json"
        assert invoke("check", other, "--out", policy)[0] == 0
        results = {}
        for cap, status in ((15, "UNKNOWN"), (16, "VERIFIED")):
            code, out, err = invoke("replay", other, policy, "--all", "--replay-budget", cap)
            assert code == 0, err
            metrics = json.loads(out)
            assert metrics["status"] == status and metrics["required_steps"] == 16
            assert metrics["verified"] == (4 if status == "VERIFIED" else 0)
            results[cap] = metrics
        code, _, err = invoke("replay", other, policy, "--all", "--replay-budget", -1)
        assert code == 2
        result.update(four_world_budget_results=results, invalid_budget=[code, err.strip()])
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    trial("--before" in sys.argv)
