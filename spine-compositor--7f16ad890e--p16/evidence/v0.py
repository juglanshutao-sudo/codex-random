"""An independent brute-force oracle: enumerate words and marked letters."""
from itertools import combinations, product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import NoSolution, Score


def brute(words, spine, rule):
    starts = [sum(len(w)+1 for w in words[:i]) for i in range(len(words))]
    valid = set()
    for indices in combinations(range(len(words)), len(spine)):
        chosen = [words[i] for i in indices]
        marks = [[j for j, c in enumerate(w) if c == s] for w, s in zip(chosen, spine)]
        for positions in product(*marks):
            between = [chosen[i][positions[i]+1:] + chosen[i+1][:positions[i+1]]
                       for i in range(len(spine)-1)]
            if all(spine[i+1] not in gap and (rule == 50 or spine[i] not in gap)
                   for i, gap in enumerate(between)):
                valid.add(tuple(starts[k]+p for k, p in zip(indices, positions)))
    return valid


def run():
    checks = 0
    for words in product(("a", "ab", "ba", "aa"), repeat=3):
        for spine in ("a", "ab", "ba", "aa", "aba", "aab", "bbb"):
            for rule in (50, 100):
                expected = brute(words, spine, rule)
                try:
                    score = Score(" ".join(words), spine, rule)
                    actual = {tuple(row["anchor"] for row in score.edition(i))
                              for i in range(1, score.count+1)}
                    assert score.count == len(expected)
                except NoSolution:
                    actual = set()
                assert actual == expected, (words, spine, rule, expected, actual)
                checks += 1
    print(f"{checks} exhaustive comparisons passed (all editions, two rules).")


if __name__ == "__main__":
    run()
