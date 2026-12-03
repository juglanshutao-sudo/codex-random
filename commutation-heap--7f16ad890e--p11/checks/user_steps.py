"""Check arbitrary user-authored walks against a direct labelled-occurrence oracle."""
import json
from itertools import combinations, product
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from heaptrace import replay_steps


def cli(case, steps, limit=20, code=0, raw=None):
    proc = subprocess.run([sys.executable, "-B", "trace.py", "replay", case, steps,
                           "--limit", str(limit)], cwd=ROOT, capture_output=True,
                          text=True, input=raw)
    assert proc.returncode == code, (proc.returncode, proc.stdout, proc.stderr)
    if code == 2:
        assert "trace:" in proc.stderr and not proc.stdout
        return []
    return [json.loads(s) for s in proc.stdout.splitlines()]


def acceptance():
    case = "examples/equivalent.json"
    moves = "examples/detour.steps.json"
    shown = cli(case, moves)
    assert [s["at"] for s in shown[:-1]] == [2, 2, 2, 1]
    assert shown[-1] == {"verified": True, "applied": 4, "shown": 4}
    assert shown[0]["source_indices"] == [2, 3] and shown[1]["source_indices"] == [3, 2]
    assert shown[3]["after"] == json.loads((ROOT / case).read_text())["right"]
    assert cli(case, moves, 1)[-1] == {"verified": True, "applied": 4, "shown": 1}
    print("nonminimal four-step walk (shortest=2)", json.dumps(shown, ensure_ascii=False))

    bad = cli(case, "examples/blocked.steps.json", 0, 1)
    assert bad == [{"verified": False, "reason": "dependent", "step": 3, "at": 0,
                    "applied": 2, "shown": 0, "pair_before": ["open", "read:amber"],
                    "source_indices": [0, 3]}]
    print("first illegal step, hidden prefix", bad[0])
    early = cli(case, "-", code=1, raw='{"swaps":[2]}')[-1]
    assert early["reason"] == "wrong_endpoint" and early["at"] == 1 and early["source_index"] == 1
    print("legal prefix, different endpoint", early)
    for item, reason in [(-1, "out_of_bounds"), (4, "out_of_bounds"), (True, "not_an_integer"),
                         (1.5, "not_an_integer"), (1, "dependent")]:
        result = cli(case, "-", code=1, raw=json.dumps({"swaps": [item]}))[-1]
        assert result["reason"] == reason and result["step"] == 1 and result["applied"] == 0
    for raw in ('{"swaps":true}', '{"swaps":[],"unused":0}', '{}', 'null'):
        cli(case, "-", code=2, raw=raw)
    cli(case, moves, -1, code=2)
    cli("-", "-", code=2, raw='{"left":[],"right":[],"independent":[]}')
    assert cli("examples/missing.json", "-", code=1, raw='{"swaps":[0]}')[-1]["at"] == 2


def oracle():
    alphabet = "abc"
    pairs = list(combinations(alphabet, 2))
    count = failures = 0
    for mask in range(8):
        relation = {c: set() for c in alphabet}
        for i, (a, b) in enumerate(pairs):
            if mask & (1 << i):
                relation[a].add(b)
                relation[b].add(a)
        for word in product(alphabet, repeat=3):
            for n in range(5):
                for steps in product([0, 1], repeat=n):
                    tagged = list(enumerate(word))
                    for j, k in enumerate(steps, start=1):
                        if tagged[k][1] not in relation[tagged[k+1][1]]:
                            break
                        tagged[k:k+2] = reversed(tagged[k:k+2])
                    else:
                        j = None
                    target = [a for _, a in tagged]
                    received = list(replay_steps(word, target, relation, steps, 2))[-1]
                    if j is None:
                        assert received["verified"] and received["applied"] == n
                    else:
                        assert received["reason"] == "dependent" and received["step"] == j
                        assert received["source_indices"] == [i for i, _ in tagged[k:k+2]]
                        failures += 1
                    count += 1
    print(f"literal oracle: {count} submitted paths; legal={count-failures}; first illegal steps located={failures}")


if __name__ == "__main__":
    acceptance()
    oracle()
    print("PASS")
