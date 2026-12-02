"""Count each prime's appearances along all optimal paths of a replayed proof."""
from collections import Counter

from checker import verify


def participation(source, proof):
    """Return ordered per-prime counts and reasons after checking the entire input."""
    _, total = verify(source, proof)
    chart = proof["chart"]
    states = {(i, need): (price, count) for i, need, price, count in proof["states"]}
    demand = sum(1 << r for r in proof["problem"]["on"])
    row_frequency = Counter(r for prime in chart for r in prime["on"])
    prefixes = {demand: 1}
    result = []
    for i, prime in enumerate(chart):
        mask = sum(1 << r for r in prime["on"])
        following = Counter()
        uses = 0
        for need, prefix_count in prefixes.items():
            if not need:
                continue
            price, _ = states[i, need]
            skip_price, _ = states[i + 1, need]
            if skip_price == price:
                following[need] += prefix_count
            if need & mask:
                rest = need & ~mask
                tail_price, tail_count = states[i + 1, rest]
                if tail_price is not None and prime["cost"] + tail_price == price:
                    following[rest] += prefix_count
                    uses += prefix_count * tail_count
        exclusive = [r for r in prime["on"] if row_frequency[r] == 1]
        if exclusive:
            role = "row-essential"
        elif uses == total:
            role = "cost-forced"
        elif uses:
            role = "alternative"
        else:
            role = "unused"
        result.append({"cube": prime["cube"], "uses": uses, "role": role,
                       "exclusive_rows": exclusive})
        prefixes = following
    return result
