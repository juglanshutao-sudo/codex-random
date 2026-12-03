"""Independent finite oracle: connected components of the actual swap graph."""
from collections import deque
from itertools import combinations, product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from heaptrace import compare


def components(words, relation):
    labels = {}
    for word in words:
        if word in labels:
            continue
        labels[word] = word
        queue = deque([word])
        while queue:
            state = queue.popleft()
            for j, (a, b) in enumerate(zip(state, state[1:])):
                if b not in relation[a]:
                    continue
                step = state[:j] + (b, a) + state[j + 2:]
                if step not in labels:
                    labels[step] = word
                    queue.append(step)
    return labels


def literal_check(left, right, proof, relation):
    if proof["kind"] == "swaps":
        state = list(left)
        swaps = 0
        for start, end in proof["moves"]:
            for j in range(start, end, -1):
                assert state[j - 1] in relation[state[j]]
                state[j - 1], state[j] = state[j], state[j - 1]
                swaps += 1
        assert swaps == proof["adjacent_swaps"] and state == list(right)
    else:
        letters = proof["letters"]
        assert 1 <= len(letters) <= 2 and len(set(letters)) == len(letters)
        assert len(letters) == 1 or letters[1] not in relation[letters[0]]
        p = [a for a in left if a in letters]
        q = [a for a in right if a in letters]
        assert p == proof["left"] and q == proof["right"] and p != q
        d = proof["first_difference"]
        assert d == next((j for j, (a, b) in enumerate(zip(p, q)) if a != b), min(len(p), len(q)))


def run():
    alphabet = "abc"
    pairs = list(combinations(alphabet, 2))
    words = [w for n in range(5) for w in product(alphabet, repeat=n)]
    count = equal = 0
    for mask in range(8):
        relation = {a: set() for a in alphabet}
        for i, (a, b) in enumerate(pairs):
            if mask & (1 << i):
                relation[a].add(b)
                relation[b].add(a)
        component = components(words, relation)
        for left in words:
            for right in words:
                result = compare(left, right, relation)
                expected = component[left] == component[right]
                assert result["equivalent"] == expected
                assert (result["left_layers"] == result["right_layers"]) == expected
                literal_check(left, right, result["proof"], relation)
                count += 1
                equal += int(expected)
    print(f"alphabet=abc relations=8 max_length=4 words_per_relation={len(words)}")
    print(f"ordered_comparisons={count} equal={equal} different={count-equal}")
    print("oracle=legal-adjacent-swap BFS; all classifications, layers and witnesses passed")


if __name__ == "__main__":
    run()
