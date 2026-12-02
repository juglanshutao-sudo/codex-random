"""End-to-end acceptance with exhaustive independent pricing of all legal cubes."""
import copy
import itertools
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from checker import verify
from participation import participation
from problem import normalize, read
from solver import solve

ROOT = Path(__file__).resolve().parent


def oracle(source):
    p = normalize(source)
    # Encode ternary assignments by the base-3 digits of an integer. Grow
    # covers one legal cube at a time, retaining the cheapest cost and its
    # multiplicity for every exact union of ON minterms reached so far.
    n = len(p["variables"])
    full = sum(1 << r for r in p["on"])
    prohibited = set(range(2**n)) - set(p["on"]) - set(p["dc"])
    best = {0: (0, 1)}
    for word in range(3**n):
        price = p["term_cost"]
        mask = bits = 0
        for j in range(n):
            digit = (word // 3**j) % 3
            if digit != 2:
                mask |= 1 << j
                bits |= digit << j
                price += p["literal_costs"][p["variables"][n - 1 - j]][digit]
        if any(r & mask == bits for r in prohibited):
            continue
        hits = sum(1 << r for r in p["on"] if r & mask == bits)
        if not hits:
            continue
        for covered, (cost, ways) in list(best.items()):
            union = covered | hits
            new = cost + price
            old, count = best.get(union, (float("inf"), 0))
            if new < old:
                best[union] = (new, ways)
            elif new == old:
                best[union] = (old, count + ways)
    return best[full]


def enumerate_participation(source):
    """Enumerate literal subsets independently, using full assignment sets."""
    p = normalize(source)
    names = p["variables"]
    on = set(p["on"])
    terms = {}
    for digits in itertools.product("01-", repeat=len(names)):
        pattern = "".join(digits)
        covered = {n for n, word in enumerate(itertools.product("01", repeat=len(names)))
                   if all(c == "-" or c == bit for c, bit in zip(pattern, word))}
        if covered & on and covered <= on | set(p["dc"]):
            price = p["term_cost"] + sum(p["literal_costs"][var][int(bit)]
                                         for var, bit in zip(names, digits) if bit != "-")
            terms[pattern] = (covered, price)
    primes = [key for key, (cover, _) in terms.items()
              if not any(cover < other for other, _ in terms.values())]
    # Two inputs permit brute force over every eligible cube, including nonprimes.
    # Use the independent maximal-subcube set in the larger fixtures.
    candidates = list(terms) if len(names) == 2 else primes
    minimum = float("inf")
    winners = []
    for k in range(len(candidates) + 1):
        for subset in itertools.combinations(candidates, k):
            covered = set().union(*(terms[c][0] for c in subset))
            if not on <= covered:
                continue
            price = sum(terms[c][1] for c in subset)
            if price < minimum:
                minimum = price
                winners.clear()
            if price == minimum:
                winners.append(set(subset))
    expected = []
    for cube in sorted(primes):
        hits = sum(cube in winner for winner in winners)
        without = set().union(*(terms[c][0] for c in primes if c != cube))
        exclusive = sorted(on - without)
        if exclusive:
            role = "row-essential"
        elif hits == len(winners):
            role = "cost-forced"
        else:
            role = "alternative" if hits else "unused"
        expected.append({"cube": cube, "uses": hits, "role": role, "exclusive_rows": exclusive})
    return expected


def case(p, *, audit_profile=False):
    proof = solve(p)
    assert verify(p, proof) == oracle(p), p
    if audit_profile:
        assert participation(p, proof) == enumerate_participation(p), p
    return proof


def rejected(test):
    try:
        test()
    except ValueError:
        return
    raise AssertionError("accepted invalid data")


def cli(*args, status=0):
    call = subprocess.run([sys.executable, "-B", str(ROOT / "cover_clause.py"), *args],
                          cwd=ROOT, capture_output=True, text=True)
    assert call.returncode == status, (args, call)
    return call.stdout + call.stderr


def main():
    for table in itertools.product("01x", repeat=4):
        src = {"variables": ["A", "B"], "on": [i for i, c in enumerate(table) if c == "1"],
               "dc": [i for i, c in enumerate(table) if c == "x"]}
        case(src, audit_profile=True)
        case({**src, "term_cost": 3, "literal_costs": {"A": [7, 1], "B": [3, 5]}}, audit_profile=True)
    print("PASS 81 partial two-input tables × 2 pricing regimes (optimum, count and every prime frequency)")
    for signature in range(256):
        case({"variables": list("ABC"), "on": [i for i in range(8) if signature & 1 << i]},
             audit_profile=True)
    print("PASS all 256 complete three-input truth tables and per-prime counts")
    rng = random.Random(1956)
    for _ in range(72):
        table = rng.choices("01x", weights=[4, 4, 2], k=16)
        p = {"variables": list("abcd"), "on": [i for i, c in enumerate(table) if c == "1"],
             "dc": [i for i, c in enumerate(table) if c == "x"],
             "literal_costs": {c: [rng.randint(1, 9), rng.randint(1, 9)] for c in "abcd"}}
        case(p)
    print("PASS 72 seeded weighted four-input partial tables (seed 1956)")
    source = read(ROOT / "examples/sopform.json")
    proof = case(source)
    assert proof["count"] == 2 and proof["optimum"] == 6
    assert ["--11", "00--"] in proof["witnesses"]
    for label, mutate in [
            ("prime", lambda d: d["chart"].pop()),
            ("state", lambda d: d["states"].pop()),
            ("cost", lambda d: d["states"][0].__setitem__(2, 1)),
            ("count", lambda d: d.update(count=1)),
            ("duplicate", lambda d: d["witnesses"].__setitem__(0, d["witnesses"][1])),
            ("illegal", lambda d: d["witnesses"].__setitem__(0, ["----"])),
            ("bool", lambda d: d["chart"][0]["on"].__setitem__(0, True)),
            ("overpriced", lambda d: d["witnesses"][0].append(d["chart"][1]["cube"])),
            ("extra", lambda d: d["states"].append([1, 0, 0, 1])),
            ("subject", lambda d: d["problem"].update(term_cost=99))]:
        tampered = copy.deepcopy(proof)
        mutate(tampered)
        rejected(lambda: verify(source, tampered))
    print("PASS published SymPy fixture and 10 altered certificates rejected")
    for extra in ({"variables": []}, {"variables": ["A", "A"]}, {"on": [True]},
                  {"on": [4]}, {"dc": [0]}, {"dc": [1, 1]}, {"term_cost": 0},
                  {"literal_costs": {"Z": [1, 1]}}, {"literal_costs": {"A": [0, 1]}},
                  {"literal_costs": {"A": [1]}}, {"unknown": 1}):
        rejected(lambda: solve({"variables": ["A", "B"], "on": [0], **extra}))
    fixture = read(ROOT / "examples/four-covers.json")
    mixed = case(fixture, audit_profile=True)
    assert mixed["count"] == 4 and mixed["optimum"] == 15
    mixed["states"].reverse()
    rows = participation(fixture, mixed)
    assert {r["role"] for r in rows} == {"row-essential", "cost-forced", "alternative", "unused"}
    checked_profile = cli("profile", "examples/four-covers.json", "evidence/four-covers.proof.json")
    assert checked_profile == (ROOT / "evidence/four-covers-profile.txt").read_text()
    assert checked_profile == cli("profile", "examples/four-covers.json")
    assert "11, 15" in cli("profile", "examples/sopform.json", "evidence/sopform.proof.json")
    assert "1/2" in cli("profile", "examples/bridge.json", "evidence/bridge.proof.json")
    assert "different problem" in cli("profile", "examples/repriced.json",
                                     "evidence/bridge.proof.json", status=2)
    print("PASS four-cover fixture, every role, reordered proof and legacy proof profiles")
    for filename in ("bridge", "sopform", "four-covers"):
        p = read(ROOT / f"examples/{filename}.json")
        saved = read(ROOT / f"evidence/{filename}.proof.json")
        assert saved == solve(p)
        verify(p, saved)
    with tempfile.TemporaryDirectory() as temp:
        cert = Path(temp) / "saved.json"
        text = cli("solve", "examples/bridge.json", "--proof", cert)
        assert "2 optimal cover(s)" in text and "spec  W1  W2" in text
        assert "Verified cost 2" in cli("check", "examples/bridge.json", cert)
        assert "different problem" in cli("check", "examples/repriced.json", cert, status=2)
        assert "1 optimal cover(s)" in cli("solve", "examples/repriced.json")
        assert "minterm 3 (11)" in cli("compare", "examples/bridge.json", '["--"]', status=1)
        assert "Equivalent on 2" in cli("compare", "examples/bridge.json", '["-0"]')
        assert "Error" in cli("compare", "examples/bridge.json", '["-"]', status=2)
        source = Path(temp) / "source.json"
        source_bytes = (ROOT / "examples/bridge.json").read_bytes()
        source.write_bytes(source_bytes)
        alias = Path(temp) / "same-input.json"
        alias.hardlink_to(source)
        assert "must differ" in cli("solve", source, "--proof", alias, status=2)
        assert source.read_bytes() == source_bytes == alias.read_bytes()
        # A successful export should replace the destination entry, preserving
        # any independent name for the old certificate.
        old_file = Path(temp) / "previous.json"
        old_file.write_text("existing certificate")
        output = Path(temp) / "new-proof.json"
        output.hardlink_to(old_file)
        cli("solve", source, "--proof", output)
        assert old_file.read_text() == "existing certificate"
        assert "Verified cost 2" in cli("check", source, output)
        print("PASS V2 hard-linked input rejected unchanged; unrelated output alias preserved")
        altered = read(output)
        altered["states"][0][3] += 1
        cert.write_text(json.dumps(altered))
        assert "incorrect cost/count" in cli("profile", source, cert, status=2)
        cert.write_text('{"on": [], "on": []}')
        assert "repeated JSON key" in cli("solve", cert, status=2)
    print("PASS invalid inputs, independent replay, saved evidence and real solve/check/compare CLI")
    print("PASS Cover Clause acceptance")


if __name__ == "__main__":
    main()
