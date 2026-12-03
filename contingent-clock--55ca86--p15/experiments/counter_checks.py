"""Check complete negative certificates and submit corrupted proofs to a fresh CLI process."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from certificate import verify
from game import check
from model import Network, load
from verify import random_cases


def mutations():
    net = Network(load(ROOT/"examples/before.json"))
    original = load(ROOT/"demo/before.counter.json")
    def branch(report):
        return report["counterstrategy"]["every_action_loses"][0]["then"]
    bad = deepcopy(original)
    branch(bad)["every_action_loses"].pop()
    yield "deleted action", net, bad
    bad = deepcopy(original)
    branch(bad)["every_action_loses"].append(deepcopy(branch(bad)["every_action_loses"][0]))
    yield "added duplicate action", net, bad
    bad = deepcopy(original)
    branch(bad)["every_action_loses"][0]["no_completion_in"] = {"Ready":3}
    yield "other legal duration supports alleged losing action", net, bad
    bad = deepcopy(original)
    branch(bad)["observe"] = ["Ready"]
    yield "observe future signal at t=1", net, bad
    bad = deepcopy(original)
    branch(bad)["possible_worlds"] = 1
    yield "silently drop indistinguishable worlds", net, bad
    raw = deepcopy(net.raw)
    raw["rules"][0].update(min=1, max=1)
    relaxed = Network(raw)
    yield "changed rule", relaxed, original
    bad = deepcopy(original)
    bad["network_sha256"] = relaxed.digest
    yield "changed rule with forged input binding", relaxed, bad
    horizon = Network(load(ROOT/"examples/horizon.json"))
    bad = check(horizon)
    bad["counterstrategy"]["infeasible_scenario"] = deepcopy(bad["scenarios"][0])
    yield "feasible world claimed infeasible", horizon, bad


def main():
    inputs = [load(p) for p in sorted((ROOT/"examples").glob("*.json"))] + list(random_cases())
    checks = []
    for raw in inputs:
        net = Network(raw)
        report = check(net)
        if report["status"] == "UNCONTROLLABLE":
            result = verify(net, report, 2000000)
            assert result["status"] == "VERIFIED"
            checks.append(dict(case=raw["name"], **result))
    corrupt = []
    with tempfile.TemporaryDirectory() as d:
        n, p = Path(d)/"net.json", Path(d)/"proof.json"
        for name, net, proof in mutations():
            n.write_text(json.dumps(net.raw))
            p.write_text(json.dumps(proof))
            run = subprocess.run([sys.executable, "-B", "clock.py", "verify-counter", n, p],
                                 cwd=ROOT, text=True, capture_output=True)
            assert run.returncode == 2, (name, run)
            corrupt.append(dict(case=name, exit=run.returncode, error=run.stderr.strip()))
    net = Network(load(ROOT/"examples/before.json"))
    cert = load(ROOT/"demo/before.counter.json")
    needed = verify(net, cert, 100000)["work"]
    boundary = [verify(net, cert, k) for k in (needed-1, needed)]
    assert [r["status"] for r in boundary] == ["UNKNOWN", "VERIFIED"]
    print(json.dumps(dict(accepted=len(checks), rejected=len(corrupt), genuine=checks,
                          mutations=corrupt, budget_boundary=boundary), indent=2))


if __name__ == "__main__":
    main()
