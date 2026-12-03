"""Run the V2 counterexample through the two public tools, with four input representations."""
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    base = json.loads((ROOT/"examples/dense18-order.json").read_text())
    assert sum(len(f["walk"]) for f in base["faces"]) == 592
    names = list(range(18))
    random.Random(915).shuffle(names)
    results = []
    with tempfile.TemporaryDirectory() as d:
        source, output = Path(d)/"input.json", Path(d)/"proof.json"
        for label, order in [("original",range(18)), ("reverse",reversed(range(18))),
                             ("rotate3",list(range(3,18))+[0,1,2]), ("shuffle",names)]:
            data = dict(base, faces=[base["faces"][j] for j in order])
            source.write_text(json.dumps(data))
            run = subprocess.run([sys.executable,"-B",ROOT/"chains.py","--stats",source],
                                 capture_output=True, text=True, check=True)
            proof = json.loads(run.stdout)
            output.write_text(run.stdout)
            report = json.loads(subprocess.check_output([sys.executable,"-B",ROOT/"check.py",source,output]))
            stats = json.loads(run.stderr)["attempts"]
            faces = [f["id"] for f in data["faces"]]
            assert proof["face_order"] == faces
            assert proof["order"] == 6562638113490 and proof["group"]["torsion"] == [proof["order"]]
            assert report["valid"] and [a["outcome"] for a in stats] == ["resource_limit","success"]
            assert sum(a["ordering_reserve"]+a["reduction_operations"] for a in stats) <= 8192
            results.append((proof["filling"],proof["summands"]))
            print(json.dumps(dict(input_order=label,first_input_faces=faces[:3],stats=stats,replay=report)))
    assert all(res == results[0] for res in results)
    print("PASS: same original-face filling and original-edge generators across four permutations")


if __name__ == "__main__":
    main()
