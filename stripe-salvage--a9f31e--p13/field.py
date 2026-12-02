"""GF(2^8), primitive polynomial 0x11d, evaluation points 0 through 255."""
from functools import lru_cache

EXP = [0] * 510
LOG = [0] * 256
x = 1
for power in range(255):
    EXP[power] = EXP[power + 255] = x
    LOG[x] = power
    x <<= 1
    if x & 256:
        x ^= 0x11D


def mul(a, b):
    return EXP[LOG[a] + LOG[b]] if a and b else 0


@lru_cache(maxsize=16)
def denominators(nodes):
    """1 / product(x_i - x_j), independent of the evaluation target."""
    weights = []
    for i in nodes:
        value = 1
        for j in nodes:
            if j != i:
                value = mul(value, i ^ j)
        weights.append(EXP[255 - LOG[value]])
    return weights


def interpolate(nodes, target):
    """One systematic generator/decoding row, evaluated in Lagrange form."""
    if target in nodes:
        return bytes(int(node == target) for node in nodes)
    product = 1
    for node in nodes:
        product = mul(product, target ^ node)
    return bytes(mul(mul(product, weight), EXP[255 - LOG[target ^ node]])
                 for node, weight in zip(nodes, denominators(nodes)))


@lru_cache(maxsize=256)
def table(coefficient):
    return bytes(mul(coefficient, b) for b in range(256))


def combine(weights, blocks):
    """Apply one coding row to equal-length blocks, independently by byte lane."""
    result = 0
    for coefficient, block in zip(weights, blocks):
        if coefficient:
            term = block if coefficient == 1 else block.translate(table(coefficient))
            result ^= int.from_bytes(term, "little")
    return result.to_bytes(len(blocks[0]), "little")
