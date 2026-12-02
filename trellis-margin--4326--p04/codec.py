"""Zero-terminated (7,5)_8 binary convolutional code, BPSK 0 -> +1."""
import math


def transition(state, bit):
    recent, older = state >> 1, state & 1
    parity = (bit ^ recent ^ older, bit ^ older)
    return (bit << 1) | recent, parity


def encode(message):
    bits = tuple(message)
    if not bits or any(bit not in (0, 1) for bit in bits):
        raise ValueError("a payload must contain one or more binary digits")
    state = 0
    out = []
    for bit in bits + (0, 0):
        state, pair = transition(state, bit)
        out.extend(pair)
    return tuple(out)


# Iterate predecessors in increasing state order; an exact tie keeps the first.
EDGES = [(old, *transition(old, bit)) for old in range(4) for bit in (0, 1)]


def decode(received, mode):
    rx = tuple(received)
    if len(rx) < 6 or len(rx) % 2 or not all(math.isfinite(y) for y in rx):
        raise ValueError("a terminated observation needs at least three finite pairs")
    if mode not in ("hard", "soft"):
        raise ValueError("mode must be hard or soft")

    if mode == "soft":
        # Every binary64 value is exactly n / 2**k. Express one frame in
        # common units before adding metrics, retaining even subnormal evidence.
        ratios = [value.as_integer_ratio() for value in rx]
        bits = max(den.bit_length() for _, den in ratios)
        samples = [num << (bits - den.bit_length()) for num, den in ratios]
    else:
        samples = [1 if value >= 0 else -1 for value in rx]

    scores = [0, None, None, None]
    survivors = []
    for first, second in zip(samples[::2], samples[1::2]):
        # For soft observations the difference of squared distances is 4*y.
        # Removing path-independent constants and a positive factor preserves ML.
        costs = ((0, second), (first, first + second))
        upcoming = [None] * 4
        parents = [0] * 4
        for old, new, (a, b) in EDGES:
            if scores[old] is None:
                continue
            candidate = scores[old] + costs[a][b]
            if upcoming[new] is None or candidate < upcoming[new]:
                upcoming[new] = candidate
                parents[new] = old
        survivors.append(parents)
        scores = upcoming

    # Final state 00 implies last two input digits were both zero.
    state = 0
    reversed_bits = []
    for parents in reversed(survivors):
        reversed_bits.append(state >> 1)
        state = parents[state]
    return tuple(reversed_bits[::-1][:-2])
