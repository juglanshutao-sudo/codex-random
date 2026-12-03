"""Replay fixed node-budget comparisons and isolated verifier mutation trials."""
import copy
import json
from math import gcd
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from build import build


def sample_rows():
    # Start with the Fermat prime 65537. Select the first admissible k per layer.
    q = 65537
    rows = []
    for _ in range(6):
        for k in range(10002, 20000, 4):
            n = k*q+1
            if q*q > n and any(pow(a, n-1, n) == 1 and gcd(pow(a, k, n)-1, n) == 1
                               for a in range(2, 9)):
                rows.append([n, q])
                q = n
                break
        else:
            raise RuntimeError("no candidate in the fixed multiplier range")
    return list(reversed(rows))


def bench(n, rows):
    cases = []
    for trial in (2, 100000):
        for provided in (0, 1, 4, 5, 6):
            args = dict(trial=trial, bases=64, factor_hints=rows[:provided])
            result = build(n, nodes=512, **args)
            record = {"trial": trial, "bases": 64, "hint_rows": provided,
                      "status_at_512_nodes": result["status"]}
            if result["status"] == "prime":
                record["first_successful_node_budget"] = next(
                    budget for budget in range(1, 513) if build(n, nodes=budget, **args)["status"] == "prime")
            else:
                record["visited_at_512_nodes"] = result["budget"]["visited"]
                record["root_known_F"] = result["F"]
            cases.append(record)
    return cases


def mutations(node, path=()):
    yield (path + ("n",), node["n"] + 1, "target mismatch")
    for i, edge in enumerate(node.get("factors", [])):
        base_path = path + ("factors", i)
        # n-1 passes Fermat on these odd nodes. The order gcd must reject it.
        yield (base_path + ("a",), node["n"] - 1, "order gcd")
        yield from mutations(edge["proof"], base_path + ("proof",))


def isolated_replay(n, cert):
    trials = []
    with tempfile.TemporaryDirectory() as tmp:
        area = Path(tmp)
        shutil.copy(ROOT/"verify.py", area/"verify.py")
        def run(doc):
            (area/"proof.json").write_text(json.dumps(doc), encoding="utf-8")
            return subprocess.run([sys.executable,"-I","verify.py",str(n),"proof.json"],
                                  cwd=area, text=True, capture_output=True)
        good = run(cert)
        if good.returncode != 0:
            raise RuntimeError(good.stderr)
        for path, replacement, expected in mutations(cert["proof"]):
            changed = copy.deepcopy(cert)
            ptr = changed["proof"]
            for key in path[:-1]:
                ptr = ptr[key]
            ptr[path[-1]] = replacement
            bad = run(changed)
            if bad.returncode != 1 or expected not in bad.stderr:
                raise RuntimeError(f"unexpected verifier result for {path}: {bad}")
            trials.append({"location": list(path), "changed_to": replacement,
                           "rejection": bad.stderr.strip()})
        return {"copied_files": sorted(p.name for p in area.iterdir()),
                "verified": good.stdout.strip(), "rejections": trials}


def main():
    rows = json.loads((ROOT/"examples"/"chain-hints.json").read_text())
    if rows != sample_rows():
        raise RuntimeError("shipped hints differ from deterministic fixture construction")
    n = rows[0][0]
    cert = build(n, trial=2, nodes=8, factor_hints=rows)
    if cert != json.loads((ROOT/"examples"/"chain-proof.json").read_text()):
        raise RuntimeError("generated certificate differs from shipped example")
    broken = copy.deepcopy(rows)
    broken[-1][1] *= 2
    fail = build(n, trial=2, factor_hints=broken)
    if fail["status"] != "inconclusive":
        raise RuntimeError("composite factor hint altered the conclusion")
    child = fail
    for _, q in broken:
        child = next(x for x in child["attempted_factors"] if x["q"] == q)
    if child["witness"]["factor"] != 2:
        raise RuntimeError("missing composite factor evidence")
    print(json.dumps({"target": n, "bits": n.bit_length(), "trials": bench(n, rows),
                      "composite_hint": broken[-1], "composite_hint_result": child,
                      "isolated": isolated_replay(n, cert)}, indent=2))


if __name__ == "__main__":
    main()
