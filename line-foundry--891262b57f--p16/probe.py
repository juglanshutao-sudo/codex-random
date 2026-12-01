"""V0: exhaustive costs for a small, preregistered family before building the DP."""
import itertools
import json
from oracle import enumerate_segment, score_line


def greedy(words, width):
    pos, total, previous = 0, 0, None
    while pos < len(words):
        for end in range(len(words), pos, -1):
            terminal = end == len(words)
            result = score_line(" ".join(words[pos:end]), "end" if terminal else "space",
                                width, previous, (45, 160, 70))
            if result:
                break
        else:
            return None
        score, previous = result
        total += score
        pos = end
    return total


if __name__ == "__main__":
    counts = {"equal": 0, "global_lower": 0}
    first = None
    for lengths in itertools.product((1, 3, 5), repeat=4):
        words = ["x" * n for n in lengths]
        for width in (5, 6, 7, 8):
            baseline = greedy(words, width)
            optimum, ties = enumerate_segment(" ".join(words), width)
            assert baseline >= optimum
            key = "global_lower" if optimum < baseline else "equal"
            counts[key] += 1
            if first is None and key == "global_lower":
                first = dict(words=words, width=width, greedy=baseline, optimum=optimum, ties=ties)
    print(json.dumps(dict(counts=counts, first_difference=first), indent=2))
