import copy
import itertools
import json
import math
import random
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from check_volume import bareiss, check
from documents import matrix_from
from volume import residue, solve
from workloads import grid_cofactor, oriented_basis


def leibniz(a):
    value = 0
    for permutation in itertools.permutations(range(len(a))):
        inversions = sum(x > y for i, x in enumerate(permutation) for y in permutation[i+1:])
        value += (-1)**inversions * math.prod(a[i][j] for i, j in enumerate(permutation))
    return value


def rejected(call, snippet):
    try:
        call()
    except ValueError as exc:
        assert snippet in str(exc), str(exc)
    else:
        raise AssertionError(f"expected rejection containing {snippet!r}")


def certify(a, expected, small=False):
    proof = solve(a, small)
    assert int(proof["determinant"]) == expected
    assert check(a, proof)["verified"]
    return proof


rng = random.Random(1616)
count = 0
for n in range(7):
    for _ in range(10):
        a = [[rng.randint(-17, 17) for _ in range(n)] for _ in range(n)]
        expected = leibniz(a)
        certify(a, expected, small=True)
        for prime in [2, 3, 5, 7, 101]:
            assert residue(a, prime) == expected % prime
        count += 1
print(f"Leibniz expansion matched {count} matrices (dimensions 0–6), {count*5} prime residues")

basis, det = oriented_basis()
certify(basis, det)
proof = solve(basis, factor=False)
assert proof["prime_residues"][0] == [1_000_000_007, 0] and det < 0
assert basis == matrix_from(ROOT/"examples/oriented-basis.json")
assert grid_cofactor(4) == matrix_from(ROOT/"examples/grid-4x4.json")
certify(grid_cofactor(4), 100352, small=True)
certify([[1, 2, 3], [2, 4, 6], [4, 1, 3]], 0, small=True)
assert not certify([[1, 0], [3, 0]], 0)["prime_residues"]
assert not certify([[0, 0], [1, 3]], 0)["prime_residues"]
assert certify([[0, 2], [5, 1]], -10, True)["prime_residues"][0] == [2, 0]
print(f"4×4 grid cofactor = 100352; signed basis = {det}; bad prime, pivot and zero witnesses passed")

# Truncate an otherwise correct transcript at the exact signed ambiguity threshold.
ambiguous = solve([[1]], True)
ambiguous.update(prime_residues=[[2, 1]], modulus="2")
rejected(lambda: check([[1]], ambiguous), "insufficient modulus")
for key, bad, message in [
        ("matrix_sha256", "0"*64, "fingerprint"), ("dimension", True, "dimension"),
        ("modulus", "1", "product"), ("hadamard_bound", "0", "bound"),
        ("determinant", "-0", "canonical"), ("determinant", str(det+1), "residue"),
        ("prime_residues", [[4, 0]], "composite"),
        ("prime_residues", [proof["prime_residues"][0]]*2, "duplicate"),
        ("prime_residues", [[1_000_000_007, False]], "residue")]:
    changed = copy.deepcopy(proof)
    changed[key] = bad
    rejected(lambda: check(basis, changed), message)
print("10 certificate mutations rejected, including exact equality M = 2B")

with tempfile.TemporaryDirectory(dir=ROOT) as directory:
    place = Path(directory)
    inp, out = place/"input.json", place/"proof.json"
    for raw, msg in [('[[true]]', 'entry'), ('[[1.3]]', 'entry'), ('[[]]', 'square'),
                     ('[["01"]]', 'entry'), ('null', 'array'),
                     (json.dumps([[1<<1024]]), 'entry')]:
        inp.write_text(raw)
        rejected(lambda: matrix_from(inp), msg)
    inp.write_text(json.dumps([[str(x) for x in row] for row in basis], indent=4))
    subprocess.run([sys.executable, ROOT/"volume.py", inp, "--direct", "-o", out], check=True)
    report = subprocess.check_output([sys.executable, ROOT/"check_volume.py", inp, out], text=True)
    assert json.loads(report)["determinant"] == str(det)
    assert json.loads(out.read_text()) == proof
    old_proof = out.read_bytes()
    inp.write_text("[[false]]")
    assert subprocess.run([sys.executable, ROOT/"volume.py", inp, "-o", out],
                          capture_output=True).returncode != 0
    assert out.read_bytes() == old_proof
    inp.write_text("[[1]]")
    run = subprocess.run([sys.executable, ROOT/"volume.py", inp, "-o", inp], capture_output=True)
    assert run.returncode and inp.read_text() == "[[1]]"
    out.write_text('{"format":"x","format":"integer-volume/1"}')
    run = subprocess.run([sys.executable, ROOT/"check_volume.py", inp, out], capture_output=True)
    assert run.returncode and b"duplicate JSON key" in run.stderr
print("fresh CLI processes wrote and reopened proof; preserved prior output on error; malformed input checks passed")

# Above Python 3.11+'s default 4300 decimal digits, still under the specified file limits.
huge = (1<<1000)-1
rows = [[huge if i == j else 0 for j in range(15)] for i in range(15)]
large_proof = certify(rows, huge**15)
print(f"1000-bit diagonal entries, {len(large_proof['determinant'])} output digits, "
      f"{len(large_proof['prime_residues'])} distinct primes")
