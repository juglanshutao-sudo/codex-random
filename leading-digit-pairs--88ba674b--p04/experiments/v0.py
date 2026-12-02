"""Independent exact integer ground truth for initial prefixes."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pairs import core, count_pairs, leading_digit, predictions

rows = []
for a in [1, 2, 3, 4, 5, 8, 9, 10, 20, 25, 50, 99, 100, 999]:
    exact = [int(str(a**n)[0]) for n in range(121)]
    got = [leading_digit(core(a), n) for n in range(121)]
    pred, _ = predictions(a)
    counts = count_pairs(exact)
    bad = [i for i, (x, y) in enumerate(zip(got, exact)) if x != y]
    impossible = [i for i, (p, c) in enumerate(zip(pred, counts)) if not p and c]
    rotation_mass_error = abs(sum(pred) - 1)
    rows.append(dict(base=a, exact_digits=''.join(map(str, exact)), mismatched_exponents=bad,
                     observed_forbidden_indices=impossible, rotation_mass_error=rotation_mass_error))
    assert not bad and not impossible and rotation_mass_error <= 1e-12
print(json.dumps(rows, ensure_ascii=False, indent=2))
