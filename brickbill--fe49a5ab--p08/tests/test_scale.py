import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest
from collections import Counter

from test_brickbill import ref, run
from scale import model


class WeightedBillTests(unittest.TestCase):
    def test_large_counts_and_bounded_provenance(self):
        with TemporaryDirectory() as d:
            path = Path(d)/"repeat.mpd"
            path.write_text(model(35))
            obj = json.loads(run(path, "--trace", "3004.dat", "--trace-limit", 3).stdout)
            self.assertEqual(obj["total"], 2**37)
            self.assertEqual(obj["trace"], dict(total_occurrences=2**36, shown=3, truncated=True))
            witnesses = obj["occurrences"]
            self.assertEqual(len({tuple(map(tuple,p["path"])) for p in witnesses}), 3)
            self.assertEqual([p["color"] for p in witnesses], ["1"]*3)
            self.assertTrue(all(len(p["path"]) == 37 for p in witnesses))
            self.assertEqual([a for a in obj["assemblies"] if a["model"] == "a9.ldr"],
                             [{"model":"a9.ldr","color":c,"instances":2**9} for c in ("1","4")])
            self.assertEqual(json.loads(run(path, "--trace", "other.dat").stdout)["occurrences"], [])

    def test_uncolored_failure_uses_a_real_path(self):
        with TemporaryDirectory() as d:
            path = Path(d)/"parents.mpd"
            path.write_text("0 FILE root.ldr\n"+ref(4, "colored.ldr")+ref(16, "other.ldr")
                            +"0 FILE colored.ldr\n"+ref(16, "shared.ldr")
                            +"0 FILE other.ldr\n"+ref(16, "shared.ldr")
                            +"0 FILE shared.ldr\n"+ref(16, "3004.dat"))
            result = run(path)
            self.assertEqual(result.returncode,2)
            self.assertIn("root.ldr:3 > other.ldr:7 > shared.ldr:9", result.stderr)

    def test_mixed_color_dags_agree_with_explicit_enumeration(self):
        rng = random.Random(183)
        for trial in range(12):
            with self.subTest(trial=trial), TemporaryDirectory() as d:
                parts = ("3004.dat","3020.dat")
                refs, text = {}, []
                for n in range(7):
                    name = f"a{n}.ldr"
                    text.append("0 FILE "+name+"\n")
                    children = [*parts, *(f"a{j}.ldr" for j in range(n+1,7))]
                    refs[name] = []
                    for _ in range(5):
                        child, local = rng.choice(children), rng.choice(["4","1","16"])
                        refs[name].append((child,local))
                        text.append(ref(local,child))
                path = Path(d)/"random.mpd"
                path.write_text("".join(text))
                expected, submodels = Counter(), Counter()
                stack = [("a0.ldr","7")]
                while stack:
                    node, inherited = stack.pop()
                    for child, local in refs[node]:
                        state = (child, inherited if local=="16" else local)
                        if child in refs:
                            submodels[state] += 1
                            stack.append(state)
                        else:
                            expected[state] += 1
                report = json.loads(run(path,"--root-color","7","--trace","3004.dat").stdout)
                self.assertEqual(expected,{(r["part"],r["color"]): r["required"] for r in report["parts"]})
                self.assertEqual(submodels,{(r["model"],r["color"]): r["instances"] for r in report["assemblies"]})
                witness = Counter((r["part"],r["color"]) for r in report["occurrences"])
                self.assertEqual(witness, {k:v for k,v in expected.items() if k[0]=="3004.dat"})


if __name__ == "__main__":
    unittest.main()
