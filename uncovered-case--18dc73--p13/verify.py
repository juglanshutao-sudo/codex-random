"""Differential checks. Enumeration only occurs in this validation harness."""
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys

from matchspec import ANY, Term, external, first_match, load_spec, matches, parse_term, read_json, variants
from uncover import analyze


ROOT = Path(__file__).resolve().parent


def ground_values(types, ref):
    for tag, fields in variants(types, ref).items():
        for children in itertools.product(*(ground_values(types, t) for t in fields)):
            yield Term(tag, children)


def compare(spec, values):
    report = analyze(spec)
    assert report["status"] != "undecided", report
    known = set()
    for i, ((_, pattern), item) in enumerate(zip(spec.arms, report["rows"], strict=True), 1):
        current = {v for v in values if matches(pattern, v)}
        added, shared = current - known, current & known
        state = "redundant" if not added else "partial" if shared else "fresh"
        assert item["status"] == state
        for key, expected in (("new_witness", added), ("overlap_witness", shared)):
            witness = item[key]
            if expected:
                value = parse_term(witness, spec.subject, spec.types, "witness", True)
                assert value in expected
                owner = first_match(spec.arms, value)
                assert owner == (i if key == "new_witness" else item["overlap_first_arm"])
            else:
                assert witness is None
        known.update(current)
    gaps = set(values) - known
    assert (report["status"] == "incomplete") == bool(gaps)
    if gaps:
        assert parse_term(report["missing_witness"], spec.subject, spec.types, "gap", True) in gaps
    else:
        assert report["missing_witness"] is None


def main():
    doc = read_json((ROOT / "examples/dispatch.json").read_text())
    spec = load_spec(doc)
    values = list(ground_values(spec.types, spec.subject))
    left = [ANY, Term("Off"), Term("On")]
    right = [ANY, Term("None"), Term("Some", (ANY,)),
             Term("Some", (Term("Off"),)), Term("Some", (Term("On"),))]
    palette = [ANY] + [Term("()", fields) for fields in itertools.product(left, right)]
    count = 0
    for n in range(4):
        for arms in itertools.product(palette, repeat=n):
            spec.arms = [(str(i), p) for i, p in enumerate(arms)]
            compare(spec, values)
            count += 1
    print(f"small differential: {count} ordered matrices, {len(values)} ground values, {len(palette)} patterns")

    nested = {"types": dict(doc["types"], Record={"Plain": [], "Wrap": [["Bit", "MaybeBit"], "MaybeBit"]}),
              "subject": "Record", "arms": []}
    spec = load_spec(nested)
    values = list(ground_values(spec.types, spec.subject))
    rng = random.Random(359)
    def prune(v):
        return ANY if rng.random() < 0.34 else Term(v.tag, tuple(prune(c) for c in v.children))
    for _ in range(300):
        spec.arms = [("generated", prune(rng.choice(values))) for _ in range(rng.randrange(12))]
        compare(spec, values)
    print(f"nested differential: 300 ordered matrices, {len(values)} ground values, seed 359")

    spec = load_spec(dict(doc, subject=["Bit"] * 72, arms=[{"label":"catch", "pattern":"_"}]))
    wide = analyze(spec)
    assert wide["status"] == "exhaustive"
    print(f"wide type: 2^72 possible values, catch-all proved exhaustive in {wide['work']} work units")

    def cli(*args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "uncover.py"), *args],
                              cwd=ROOT, capture_output=True, text=True)
    check = cli("check", "examples/dispatch.json", "--json", "--trace", "3")
    assert check.returncode == 0
    report = json.loads(check.stdout)
    assert len(report["trace"]) == 3 and report["omitted_events"] > 0
    replay = cli("replay", "examples/dispatch.json", json.dumps(report["missing_witness"]))
    assert replay.returncode == 0 and json.loads(replay.stdout)["first_arm"] is None
    invalid = cli("check", "examples/cycle.json")
    assert invalid.returncode == 2 and "cycle" in invalid.stderr
    budget = cli("check", "examples/dispatch.json", "--budget", "1", "--json")
    assert budget.returncode == 3 and json.loads(budget.stdout)["status"] == "undecided"
    wild = cli("replay", "examples/dispatch.json", '"_"')
    assert wild.returncode == 2 and "concrete" in wild.stderr
    print("CLI: trace capped, missing witness replayed, cycle rejected, budget undecided, wildcard replay rejected")


if __name__ == "__main__":
    main()
