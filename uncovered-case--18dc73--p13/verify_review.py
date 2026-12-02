"""Reproduce the independent review's seed, type and oracle through the public CLI."""
import itertools
import json
from collections import Counter
from pathlib import Path
import random
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
HUES = ["R", "G", "B"]
OPTIONS = ["Empty", *(["Color", c] for c in HUES)]
AXES = ["Stop", *(["Axis", ["()", c, o]] for c, o in itertools.product(HUES, OPTIONS))]
VALUES = [["()", a, o] for a, o in itertools.product(AXES, OPTIONS)]
TYPES = {"Axis": {"Stop": [], "Axis": [["Hue", "Opt"]]},
         "Opt": {"Empty": [], "Color": ["Hue"]}, "Hue": {c: [] for c in HUES}}


def call(path, action, *flags):
    proc = subprocess.run([sys.executable, "-B", str(ROOT / "uncover.py"), action,
                           str(path), *flags], capture_output=True, text=True, check=True)
    return json.loads(proc.stdout)


def accepts(pattern, value):
    if pattern == "_":
        return True
    if isinstance(pattern, str):
        return pattern == value
    return (isinstance(value, list) and pattern[0] == value[0]
            and all(accepts(p, v) for p, v in zip(pattern[1:], value[1:], strict=True)))


def cases():
    rng = random.Random(711319)

    def prune(value):
        if rng.random() < .24:
            return "_"
        return value if isinstance(value, str) else [value[0], *(prune(v) for v in value[1:])]

    for _ in range(80):
        patterns = [prune(rng.choice(VALUES)) for _ in range(rng.randrange(14))]
        yield {"types": TYPES, "subject": ["Axis", "Opt"],
               "arms": [{"label": f"row {i}", "pattern": p} for i, p in enumerate(patterns, 1)]}


def node(tree, path):
    for i in path:
        tree = tree[i]
    return tree if isinstance(tree, str) else tree[0]


def main():
    counts = Counter()
    trace_rows = 0
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "input.json"
        for doc in cases():
            path.write_text(json.dumps(doc))
            pats = [a["pattern"] for a in doc["arms"]]
            report = call(path, "check", "--json")
            covered = set()
            for i, (pat, row) in enumerate(zip(pats, report["rows"], strict=True), 1):
                indices = {k for k, v in enumerate(VALUES) if accepts(pat, v)}
                shared, fresh = indices & covered, indices - covered
                expected = "redundant" if not fresh else "partial" if shared else "fresh"
                assert row["status"] == expected
                counts[expected] += 1
                for key, group in (("new_witness", fresh), ("overlap_witness", shared)):
                    value = row[key]
                    if group:
                        assert VALUES.index(value) in group
                        first = next(j for j, earlier in enumerate(pats, 1) if accepts(earlier, value))
                        assert first == (i if key == "new_witness" else row["overlap_first_arm"])
                    else:
                        assert value is None
                covered |= indices
            missing = set(range(52)) - covered
            expected = "incomplete" if missing else "exhaustive"
            assert report["status"] == expected
            counts[expected] += 1
            value = report["missing_witness"] if missing else VALUES[0]
            if missing:
                assert VALUES.index(value) in missing
            explanation = call(path, "replay", json.dumps(value), "--explain")
            matching = [i for i, p in enumerate(pats, 1) if accepts(p, value)]
            assert explanation["first_arm"] == next(iter(matching), None)
            for i, (p, r) in enumerate(zip(pats, explanation["rows"], strict=True), 1):
                assert r["matches"] == (i in matching)
                difference = r["mismatch"]
                if i in matching:
                    assert difference is None
                else:
                    assert node(p, difference["path"]) == difference["expected"]
                    assert node(value, difference["path"]) == difference["actual"]
                    assert difference["actual"] != difference["expected"]
                trace_rows += 1
    assert counts == Counter(fresh=116, partial=82, redundant=350, exhaustive=62, incomplete=18)
    print(f"52 values, 80 CLI matrices, seed 711319: {dict(counts)}")
    print(f"{trace_rows} row explanations checked against the source terms and independent oracle")


if __name__ == "__main__":
    main()
