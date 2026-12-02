"""Binary64 selective block recomputation. Uses only Python's standard library."""
import math
import random
import struct
from fractions import Fraction

POLICIES = ("ratio", "mass", "uniform", "plain", "all", "fsum")
ORDERS = ("original", "shuffled", "sign", "magnitude")
FAMILIES = ("concentrated", "dispersed", "positive")
SPANS = (16, 64, 256)
TINY_RULES = ("below-floor", "relative-20")


def pairwise(values):
    level = values
    while len(level) > 1:
        summed = [a + b for a, b in zip(level[::2], level[1::2])]
        if len(level) % 2:
            summed.append(level[-1])
        level = summed
    return level[0] if level else 0.0


def kbn(values):
    total = tail = 0.0
    for value in values:
        new = total + value
        if abs(total) >= abs(value):
            tail += (total - new) + value
        else:
            tail += (value - new) + total
        total = new
    return total + tail


def exact_units(values):
    """Integer count of units of the smallest positive subnormal."""
    total = 0
    for value in values:
        n, d = value.as_integer_ratio()
        total += n << (1075 - d.bit_length())
    return total


def round_units(total):
    """Round an exact integer times 2^-1074 to nearest, ties to even."""
    magnitude = abs(total)
    shift = max(magnitude.bit_length() - 53, 0)
    high, low = divmod(magnitude, 1 << shift)
    if shift and (low > 1 << (shift - 1) or
                  (low == 1 << (shift - 1) and high % 2)):
        high += 1
    return math.ldexp(float(-high if total < 0 else high), shift - 1074)


def distance(x, y):
    """Number of binary64 steps, collapsing the two zeros."""
    def coordinate(value):
        magnitude = struct.unpack(">Q", struct.pack(">d", abs(value)))[0]
        return -magnitude if value < 0 else magnitude
    return abs(coordinate(x) - coordinate(y))


def block_stats(blocks):
    sums = [pairwise(b) for b in blocks]
    masses = [pairwise([abs(v) for v in b]) for b in blocks]
    if not all(math.isfinite(v) for v in sums + masses):
        raise ValueError("中间块和或质量溢出 binary64")
    return sums, masses


def select(sums, masses, policy, budget, seed):
    indices = range(len(sums))
    if policy == "uniform":
        return sorted(random.Random(seed).sample(indices, budget))
    if policy == "mass":
        return sorted(sorted(indices, key=lambda i: -masses[i])[:budget])
    if policy == "ratio":
        def key(i):
            if masses[i] == 0:
                return (2, 0)
            if sums[i] == 0:
                return (0, 0)
            # Compare exact ratios of the already-rounded statistics.
            return (1, -Fraction(masses[i]) / Fraction(abs(sums[i])))
        return sorted(sorted(indices, key=key)[:budget])
    raise ValueError(f"未知策略 {policy}")


def finish(sums, indices, corrected):
    values = sums.copy()
    for i in indices:
        values[i] = corrected(i)
    result = pairwise(values)
    if not math.isfinite(result):
        raise ValueError("补偿或最终归约溢出 binary64")
    return result


def run_policy(blocks, policy, budget, seed):
    if policy == "fsum":
        return math.fsum(v for b in blocks for v in b), []
    if policy == "plain":
        return finish([pairwise(b) for b in blocks], [], None), []
    if policy == "all":
        indices = list(range(len(blocks)))
        return finish([0.0]*len(blocks), indices, lambda i: kbn(blocks[i])), indices
    sums, masses = block_stats(blocks)
    indices = select(sums, masses, policy, budget, seed)
    return finish(sums, indices, lambda i: kbn(blocks[i])), indices


def compare(blocks, budget, seed):
    """Share identical intermediate evaluations only during accuracy trials."""
    sums, masses = block_stats(blocks)
    corrected = [kbn(b) for b in blocks]
    results = {}
    for policy in POLICIES:
        if policy == "fsum":
            results[policy] = run_policy(blocks, policy, budget, seed)
            continue
        if policy == "all":
            idx = list(range(len(blocks)))
        elif policy == "plain":
            idx = []
        else:
            idx = select(sums, masses, policy, budget, seed)
        results[policy] = finish(sums, idx, corrected.__getitem__), idx
    return results


def split(values, count, budget):
    if count < 1 or not values or len(values) % count:
        raise ValueError("序列须非空，长度必须可均分到正数个块中")
    if not 0 <= budget <= count:
        raise ValueError("预算必须介于 0 和块数之间")
    if not all(math.isfinite(v) for v in values):
        raise ValueError("输入只能含有限 binary64 数值")
    width = len(values) // count
    return [values[i:i+width] for i in range(0, len(values), width)]


def innovation_shift(span, tiny_rule):
    if tiny_rule == "relative-20":
        return 20
    if tiny_rule == "below-floor":
        return span + 20
    raise ValueError(f"未知小量生成规则 {tiny_rule}")


def base_arrays(span, seed, tiny_rule="below-floor"):
    shift = innovation_shift(span, tiny_rule)
    rng = random.Random(span * 1000003 + seed)
    def draw(extra=0):
        sign = rng.choice((-1, 1))
        significand = rng.randint(1 << 19, (1 << 20) - 1)
        return math.ldexp(sign * significand, -19 - rng.randint(0, span) - extra)
    special = []
    for _ in range(4):
        block = []
        for _ in range(60):
            val = draw()
            block.extend([val, -val])
        block.extend(draw(shift) for _ in range(4))
        block.extend(draw() for _ in range(4))
        rng.shuffle(block)
        special.append(block)
    ordinary = [draw() for _ in range(28*128)]
    positions = sorted(rng.sample(range(32), 4))
    ordinary_iter = iter(ordinary)
    by_index = dict(zip(positions, special))
    concentrated = []
    for i in range(32):
        concentrated.extend(by_index[i] if i in by_index else
                            [next(ordinary_iter) for _ in range(128)])
    flat = [v for b in special for v in b]
    distributed = []
    for i in range(32):
        distributed.extend(flat[i::32])
        distributed.extend(ordinary[i*112:(i+1)*112])
    return {"concentrated": concentrated, "dispersed": distributed,
            "positive": [abs(v) for v in concentrated]}


def permutation(values, order, seed):
    if order == "original":
        return values.copy()
    if order == "shuffled":
        shuffled = values.copy()
        random.Random(seed).shuffle(shuffled)
        return shuffled
    if order == "sign":
        return sorted(values, key=lambda v: v >= 0)
    if order == "magnitude":
        return sorted(values, key=abs)
    raise ValueError(f"未知排列 {order}")
