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


def augmented_basis(rows):
    """Insert equations by largest pivot. A nonzero dependent RHS is inconsistent."""
    basis = {}
    for mask, value in rows:
        while mask:
            pivot = mask.bit_length() - 1
            if pivot not in basis:
                basis[pivot] = mask, value
                break
            previous, rhs = basis[pivot]
            mask ^= previous
            value ^= rhs
        if mask == 0 and value:
            raise ValueError("contradictory packet payloads")
    return basis


def rank_of(rows):
    return len(augmented_basis(rows))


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


def back_substitute(basis, k):
    solution = {}
    for pivot in range(k):
        mask, rhs = basis[pivot]
        for lower in bits(mask ^ (1 << pivot)):
            rhs ^= solution[lower]
        solution[pivot] = rhs
    return solution


def receive(rows, k, width, length, digest, decoder="peel"):
    if decoder not in ("peel", "hybrid"):
        raise ValueError("unknown decoder")
    basis = augmented_basis(rows)
    rank = len(basis)
    known = peel(rows, k)
    peeled = len(known)
    if decoder == "hybrid" and peeled < k and rank == k:
        known = back_substitute(basis, k)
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
    return {"received": len(rows), "rank": rank, "peeled": peeled,
            "initial_singletons": sum(mask.bit_count() == 1 for mask, _ in rows),
            "status": status}, data


CHANNEL_BLOCK = 4096


def channel_block(seed, block):
    # Block zero preserves the pre-registered V1 experiment's trajectories.
    key = f"channel/{seed}" if block == 0 else f"channel/{seed}/{block}"
    return random.Random(key)


def lost_sequences(numbers, seed, loss):
    """Same sequence ID always sees the same channel coin, including sparse mailbags."""
    if not 0 <= loss <= 1:
        raise ValueError("loss must be between 0 and 1")
    previous_block = None
    lost = set()
    for seq in sorted(set(numbers)):
        block, offset = divmod(seq, CHANNEL_BLOCK)
        if block != previous_block:
            generator = channel_block(seed, block)
            cursor = 0
            previous_block = block
        for _ in range(cursor, offset):
            generator.random()
        if generator.random() < loss:
            lost.add(seq)
        cursor = offset + 1
    return lost


def erasures(seed, loss):
    if not 0 <= loss <= 1:
        raise ValueError("loss must be between 0 and 1")
    for block in range(2**32 // CHANNEL_BLOCK):
        channel = channel_block(seed, block)
        for _ in range(CHANNEL_BLOCK):
            yield channel.random() < loss
