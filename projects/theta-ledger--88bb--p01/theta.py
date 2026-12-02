"""Fixed-budget resemblance sketches over unsigned 64-bit integer IDs."""
import argparse
import json
import random
from dataclasses import dataclass
from pathlib import Path

import numpy as np

U64 = np.uint64
MAX_ID = 2**64 - 1


def ids(values):
    """Canonical sorted, distinct uint64 identifiers, with lossless input checking."""
    if isinstance(values, np.ndarray) and values.dtype == U64 and values.ndim == 1:
        return np.unique(values)
    result = set()
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
            raise ValueError("IDs must be unsigned 64-bit integers")
        value = int(value)
        if not 0 <= value <= MAX_ID:
            raise ValueError("ID outside uint64 range")
        result.add(value)
    return np.array(sorted(result), dtype=U64)


class Plan:
    """Parameters and shared lane salts, amortized across all signatures."""
    def __init__(self, k, seed):
        if type(k) is not int or not 1 <= k <= 4096:
            raise ValueError("k must be an integer from 1 to 4096")
        if type(seed) is not int or not 0 <= seed <= MAX_ID:
            raise ValueError("seed outside uint64 range")
        self.k = k
        self.seed = seed
        rng = random.Random(seed)
        self.bottom_salt = U64(rng.getrandbits(64))
        self.lane_salts = np.array([rng.getrandbits(64) for _ in range(k)], dtype=U64)


def permute(items, salts):
    """Keyed bijections on uint64, using the SplitMix64 finalizer."""
    x = np.bitwise_xor(items, salts)
    x ^= x >> U64(30)
    x *= U64(0xbf58476d1ce4e5b9)
    x ^= x >> U64(27)
    x *= U64(0x94d049bb133111eb)
    return x ^ (x >> U64(31))


@dataclass(frozen=True)
class Signature:
    kind: str
    k: int
    seed: int
    ranks: np.ndarray


def build(distinct, plan, kind):
    """Build from an already canonicalized uint64 ID vector."""
    if kind == "bottom":
        ranks = permute(distinct, plan.bottom_salt)
        if ranks.size > plan.k:
            ranks = np.partition(ranks, plan.k - 1)[:plan.k]
        ranks = np.sort(ranks)
    elif kind == "minhash":
        ranks = np.empty(0, dtype=U64)
        if distinct.size:
            ranks = np.full(plan.k, MAX_ID, dtype=U64)
            # Bound the temporary matrix even for large input sets.
            block = max(1, (2**17) // plan.k)
            for start in range(0, len(distinct), block):
                matrix = permute(distinct[start:start + block, None], plan.lane_salts)
                np.minimum(ranks, matrix.min(axis=0), out=ranks)
    else:
        raise ValueError("unknown sketch method")
    ranks.setflags(write=False)
    return Signature(kind, plan.k, plan.seed, ranks)


def signature(values, plan, kind):
    return build(ids(values), plan, kind)


def similarity(a, b):
    if (a.kind, a.k, a.seed) != (b.kind, b.k, b.seed):
        raise ValueError("incompatible sketch method, capacity or seed")
    if not a.ranks.size or not b.ranks.size:
        return float(a.ranks.size == b.ranks.size)
    if a.kind == "minhash":
        return float(np.mean(a.ranks == b.ranks))
    retained = np.union1d(a.ranks, b.ranks)[:a.k]
    shared = np.intersect1d(a.ranks, b.ranks, assume_unique=True)
    return float(np.searchsorted(shared, retained[-1], side="right") / retained.size)


def exact(a, b):
    left, right = set(ids(a)), set(ids(b))
    union = left | right
    return len(left & right) / len(union) if union else 1.0


def main():
    parser = argparse.ArgumentParser(description="Compare two sets of uint64 IDs from JSON arrays.")
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    parser.add_argument("--k", type=int, default=64)
    parser.add_argument("--seed", type=int, default=238)
    args = parser.parse_args()
    try:
        plan = Plan(args.k, args.seed)
        arrays = [json.loads(p.read_text()) for p in (args.left, args.right)]
        if not all(isinstance(seq, list) for seq in arrays):
            raise ValueError("each input must be a JSON array")
        left, right = map(ids, arrays)
        out = dict(k=args.k, seed=args.seed, truth=exact(left, right))
        for method in ("bottom", "minhash"):
            a, b = [build(seq, plan, method) for seq in (left, right)]
            out[method] = dict(estimate=similarity(a, b), bytes=[a.ranks.nbytes, b.ranks.nbytes])
        print(json.dumps(out, indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
