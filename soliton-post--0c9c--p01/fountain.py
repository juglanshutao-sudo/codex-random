"""Finite LT packet experiments, standard-library Python 3.10+."""
import hashlib
import math
import random
from bisect import bisect_right
from collections import deque
from functools import lru_cache
from itertools import accumulate
from operator import xor
from functools import reduce

MODES = ("robust", "ideal", "fixed-mix", "cycle")


@lru_cache(maxsize=64)
def cdf(k, mode):
    if mode not in MODES or not 1 <= k <= 4096:
        raise ValueError("unsupported distribution or k (allowed 1..4096)")
    rho = [1 / k] + [1 / (d * (d - 1)) for d in range(2, k + 1)]
    if mode == "robust":
        delta = c = .1
        radius = c * math.log(k / delta) * math.sqrt(k)
        spike = max(1, min(k, math.floor(k / radius)))
        for d in range(1, spike):
            rho[d - 1] += radius / (k * d)
        rho[spike - 1] += radius * math.log(radius / delta) / k
    if mode in ("fixed-mix", "cycle"):
        rho = [0.] * k
        rho[0] = 1. if mode == "cycle" else .25
        if mode == "fixed-mix":
            rho[min(3, k) - 1] += .75
    total = sum(rho)
    curve = list(accumulate(v / total for v in rho))
    curve[-1] = 1.0
    return curve


def indices(k, mode, seed, sequence):
    if mode == "cycle":
        return [sequence % k]
    rng = random.Random(f"packet/{seed}/{sequence}")
    degree = 1 + bisect_right(cdf(k, mode), rng.random())
    return rng.sample(range(k), degree)


def split_data(data, k):
    if not 1 <= k <= 4096:
        raise ValueError("k must be in 1..4096")
    width = max(1, (len(data) + k - 1) // k)
    padded = data.ljust(k * width, b"\0")
    return width, [int.from_bytes(padded[i:i+width], "big")
                   for i in range(0, len(padded), width)]


def encode(parts, mode, seed, sequence):
    picks = indices(len(parts), mode, seed, sequence)
    mask = sum(1 << bit for bit in picks)
    return mask, reduce(xor, (parts[i] for i in picks))


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def rank_of(rows):
    basis = {}
    for mask, _ in rows:
        while mask:
            pivot = mask.bit_length() - 1
            if pivot not in basis:
                basis[pivot] = mask
                break
            mask ^= basis[pivot]
    return len(basis)


def peel(rows, k):
    """Each coefficient edge is visited once when its variable is released."""
    work = [list(row) for row in rows]
    neighbors = [[] for _ in range(k)]
    ready = deque()
    for n, (mask, _) in enumerate(rows):
        if mask.bit_count() == 1:
            ready.append(n)
        for b in bits(mask):
            neighbors[b].append(n)
    known = {}
    while ready:
        mask, value = work[ready.popleft()]
        if not mask:
            continue
        b = mask.bit_length() - 1
        known[b] = value
        for n in neighbors[b]:
            work[n][0] ^= mask
            work[n][1] ^= value
            if work[n][0].bit_count() == 1:
                ready.append(n)
    if any(mask == 0 and value for mask, value in work):
        raise ValueError("contradictory packet payloads")
    return known


def receive(rows, k, width, length, digest):
    rank = rank_of(rows)
    known = peel(rows, k)
    status = "verified"
    data = None
    if len(known) < k:
        if len(rows) < k:
            status = "too_few"
        elif rank < k:
            status = "rank_deficient"
        else:
            status = "peel_stall"
    else:
        data = b"".join(known[i].to_bytes(width, "big") for i in range(k))[:length]
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("SHA-256 mismatch on recovered payload")
    return {"received": len(rows), "rank": rank, "peeled": len(known),
            "initial_singletons": sum(mask.bit_count() == 1 for mask, _ in rows),
            "status": status}, data


def erasures(seed, loss):
    if not 0 <= loss <= 1:
        raise ValueError("loss must be between 0 and 1")
    channel = random.Random(f"channel/{seed}")
    while True:
        yield channel.random() < loss
