"""Reproduce supported optima and families through the user-facing CLI."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def execute(script, *args, code=0):
    p = subprocess.run([sys.executable, str(ROOT / script), *map(str, args)],
                       text=True, capture_output=True, check=False)
    assert p.returncode == code, (args, p.stdout, p.stderr)
    return json.loads(p.stdout)


# OEIS A003022 starts at n=2. For the singleton, the unique span is zero.
known = [0, 1, 3, 6, 11, 17, 25, 34, 44, 55]
with TemporaryDirectory(prefix="ruler-golomb-") as temp:
    certificate = Path(temp) / "certificate.json"
    for n, expected in enumerate(known, 1):
        doc = execute("ruler.py", "solve", n, "--all")
        assert doc["length"] == expected
        certificate.write_text(json.dumps(doc))
        result = execute("verify.py", certificate)
        assert result["verified"] and result["reflection_classes"] == len(doc["representatives"])
        print(n, expected, result["reflection_classes"], result["prefixes_visited"])

    certificate.write_text(json.dumps({"format": "golomb-optimum/1", "order": 4,
                                       "length": 7, "marks": [0, 1, 3, 7]}))
    assert "shorter ruler found" in execute("verify.py", certificate, code=1)["error"]
    assert "duplicate" in execute("verify.py", ROOT / "evidence/ambiguous.json", code=1)["error"]
    family = execute("ruler.py", "solve", 5, "--all")
    family["representatives"].pop()
    certificate.write_text(json.dumps(family))
    assert "incomplete family" in execute("verify.py", certificate, code=1)["error"]

valid = execute("ruler.py", "check", "--pairs", -8, -7, -4, 1, 3)
assert valid["length"] == 11 and len(valid["measurements"]) == 10
assert valid["measurements"][0] == {"distance": 1, "pair": [-8, -7]}
assert execute("ruler.py", "check", 4, 8, 11, 7, code=1)["pairs"] == [[4, 8], [7, 11]]
repeated = execute("ruler.py", "check", 7, 2, 4, 7, code=1)
assert repeated["input_indices"] == [0, 3]
print("nonoptimal / repeated JSON key / incomplete class list / negative coordinates / collisions / duplicate sites: passed")
