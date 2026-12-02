"""Check symbolic cover certificates against the 52-value external oracle."""
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from matchspec import load_spec
from uncover import cover_certificate
from verify_review import VALUES, accepts, call, cases

ROOT = Path(__file__).resolve().parent


def main():
    counts = Counter()
    max_core = 0
    for doc in cases():
        spec = load_spec(doc)
        subsets = [{j for j, value in enumerate(VALUES) if accepts(arm["pattern"], value)}
                   for arm in doc["arms"]]
        for arm, target in enumerate(subsets, 1):
            cert = cover_certificate(spec, arm, 100000)
            if cert["status"] == "reachable":
                value = VALUES.index(cert["new_witness"])
                assert value in target and all(value not in s for s in subsets[:arm - 1])
            else:
                assert cert["status"] == "covered"
                core = [m["arm"] for m in cert["members"]]
                assert core == sorted(set(core)) and all(0 < i < arm for i in core)
                assert target <= set().union(*(subsets[i - 1] for i in core))
                for m in cert["members"]:
                    i, value = m["arm"], VALUES.index(m["private_witness"])
                    assert value in target & subsets[i - 1]
                    assert all(value not in subsets[j - 1] for j in core if j != i)
                    assert next(j for j, s in enumerate(subsets, 1) if value in s) == m["original_first_arm"]
                max_core = max(max_core, len(core))
            counts[cert["status"]] += 1
    print(f"52-value oracle, 548 arm queries: {dict(counts)}, largest returned core = {max_core} rows")

    with TemporaryDirectory() as temporary:
        path = Path(temporary) / "wide.json"
        def half(tag):
            return ["()", tag, *(["_"] * 71)]
        doc = {"types": {"Bit": {"Off": [], "On": []}}, "subject": ["Bit"] * 72,
               "arms": [{"label": "left", "pattern": half("Off")},
                        {"label": "right", "pattern": half("On")},
                        {"label": "all", "pattern": "_"}]}
        path.write_text(json.dumps(doc))
        result = call(path, "cover", "3")
        assert [m["arm"] for m in result["members"]] == [1, 2]
        for member in result["members"]:
            replay = call(path, "replay", json.dumps(member["private_witness"]))
            assert replay["first_arm"] == member["arm"]
        print(f"2^72 possible inputs: both covering halves required, two witnesses replayed; {result['work']} units")

    spec = load_spec(json.loads((ROOT / "examples/joint-cover.json").read_text()))
    full = cover_certificate(spec, 5, 100000)
    assert [m["arm"] for m in full["members"]] == [2, 3]
    assert full["members"][0]["original_first_arm"] == 1
    three = {"types": {"Color": {"R": [], "G": [], "B": []}}, "subject": "Color",
             "arms": [{"label": str(i), "pattern": p}
                      for i, p in enumerate(["R", "G", "B", "_", "_"], 1)]}
    alternative = cover_certificate(load_spec(three), 5, 100000)
    assert [m["arm"] for m in alternative["members"]] == [1, 2, 3]
    print("R/G/B/catchall: earlier irredundant triple retained; the later catchall alone would also suffice")
    for limit in range(1, full["work"]):
        short = cover_certificate(spec, 5, limit)
        assert short["status"] == "undecided" and "members" not in short and short["work"] == limit
    print(f"joint cover [2,3] proven at {full['work']} units; all smaller positive budgets return undecided")


if __name__ == "__main__":
    main()
