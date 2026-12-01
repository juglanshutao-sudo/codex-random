"""Generate synthetic alignment columns, encode them, compare absolute occupancy."""
from collections import Counter
from itertools import groupby
import random

from samledger import audit


# Per-column semantics of the generator. The auditor only receives serialized SAM.
# (query width, reference width, covered reference columns)
COLUMNS = {
    "M": (1,1,1), "=": (1,1,1), "X": (1,1,1), "D": (0,1,0), "N": (0,1,0),
    "I": (1,0,0), "P": (0,0,0), "H": (0,0,0), "S": (1,0,0),
}


def verify(trials=240):
    rng = random.Random(20261201)
    reads = positions = 0
    seen = Counter()
    for _ in range(trials):
        lengths = {"linear": 99, "ring": rng.randint(1,12)}
        expected = {name: [0] * size for name, size in lengths.items()}
        lines = [f"@SQ\tSN:{name}\tLN:{size}\tTP:{'linear' if name == 'linear' else 'circular'}"
                 for name, size in lengths.items()]
        expected_records = []
        for index in range(12):
            ref = rng.choice(list(lengths))
            pos = rng.randrange(1, 70 if ref == "linear" else lengths[ref] + 1)
            core = rng.choices(["M","=","X","D","N","I","P"], k=rng.randint(1,30))
            chars = (["H"] * rng.randrange(3) + ["S"] * rng.randrange(4) + core
                     + ["S"] * rng.randrange(4) + ["H"] * rng.randrange(3))
            flag = rng.choice([0,16,64,256,512,1024,2048,4])
            count_this = flag in {0,16,64,2048}
            cigar = "".join(f"{sum(1 for _ in g)}{op}" for op, g in groupby(chars))
            query = covered = 0
            cursor = pos - 1
            for op in chars:
                query_width, ref_width, observed = COLUMNS[op]
                if observed and count_this:
                    expected[ref][cursor % lengths[ref]] += 1
                    positions += 1
                covered += observed
                cursor += ref_width
                query += query_width
            seq = "N" * query or "*"
            lines.append(f"t{index}\t{flag}\t{ref}\t{pos}\t20\t{cigar}\t*\t0\t0\t{seq}\t*")
            expected_records.append((query, cursor, covered, flag == 4))
            seen.update(chars)
            reads += 1
        result = audit(lines)
        assert not result["diagnostics"], result["diagnostics"]
        for rec, (query, end, covered, unmapped) in zip(result["records"], expected_records):
            if unmapped:
                assert rec["status"] == "unmapped"
            else:
                assert (rec["query_consumed"],rec["end0_unrolled"],rec["aligned_bases"]) == (query,end,covered)
        for ref, values in expected.items():
            observed = [0] * len(values)
            prev_end, prev_depth = -1, 0
            for start, end, depth in result["coverage"][ref]:
                assert 0 <= start < end <= len(values) and depth > 0
                assert start >= prev_end and not (start == prev_end and depth == prev_depth)
                observed[start:end] = [depth] * (end-start)
                prev_end, prev_depth = end, depth
            assert values == observed, (ref, values, observed)
    return dict(seed=20261201, reports=trials, records=reads, included_column_observations=positions,
                operations=dict(sorted(seen.items())))


if __name__ == "__main__":
    import json
    print(json.dumps(verify(), indent=2))
