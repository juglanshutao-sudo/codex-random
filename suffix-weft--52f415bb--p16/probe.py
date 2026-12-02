"""Independent length-bounded concatenation oracle. No residual graph."""
import itertools
import json
from collections import Counter


def shortest_seen(words, limit):
    buckets = {0: {"": 1}}
    for length in range(limit + 1):
        strings = buckets.pop(length, {})
        for string, ways in strings.items():
            if ways == 2:
                return string
            for word in words:
                target_length = length + len(word)
                if target_length <= limit:
                    target = buckets.setdefault(target_length, {})
                    extension = string + word
                    target[extension] = min(2, target.get(extension, 0) + ways)
    return None


def binary_triples():
    words = ["".join(p) for n in range(1, 4)
             for p in itertools.product("01", repeat=n)]
    return itertools.combinations(words, 3)


if __name__ == "__main__":
    counts = Counter()
    for code in binary_triples():
        encoded = shortest_seen(code, 12)
        counts[str(len(encoded)) if encoded else "unresolved_to_12"] += 1
    print(json.dumps({"tested": sum(counts.values()), "lengths": counts}, indent=2))
