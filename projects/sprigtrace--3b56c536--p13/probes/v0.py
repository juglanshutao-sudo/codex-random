"""Compare the stream's symbol origins to an annotated eager rewriting experiment."""
import json


def eager(seed, rules, depth):
    word = [(char, (("axiom", i),)) for i, char in enumerate(seed)]
    for _ in range(depth):
        word = [(out, path + ((char, j),) if char in rules else path)
                for char, path in word
                for j, out in enumerate(rules.get(char, char))]
    return word


def streamed(seed, rules, depth):
    frames = [("axiom", iter(enumerate(seed)), ())]
    while frames:
        key, chars, prefix = frames[-1]
        try:
            i, char = next(chars)
        except StopIteration:
            frames.pop()
            continue
        path = prefix + ((key, i),)
        if len(frames) <= depth and char in rules:
            frames.append((char, iter(enumerate(rules[char])), path))
        else:
            yield char, path


cases = [("F", {"F": "F+F"}, 2), ("XF", {"X": "F[+X]F[-X]"}, 3),
         ("ABB", {"A": "ABC", "B": "", "C": "CC"}, 4)]
result = []
for seed, rules, depth in cases:
    actual = list(streamed(seed, rules, depth))
    assert actual == eager(seed, rules, depth)
    result.append(dict(seed=seed, rules=rules, depth=depth,
                       terminals=len(actual), trace_equal=True,
                       first=actual[:1], last=actual[-1:]))
print(json.dumps(result, indent=2))
