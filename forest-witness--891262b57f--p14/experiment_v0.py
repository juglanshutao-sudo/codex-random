"""Small exhaustive prototype for S -> S S | x, before building the chart."""
import json
from functools import lru_cache


@lru_cache(None)
def trees(tokens):
    if tokens == ("x",):
        return ["x"]
    return [f"({left} {right})" for i in range(1, len(tokens))
            for left in trees(tokens[:i]) for right in trees(tokens[i:])]


if __name__ == "__main__":
    samples = [("x",) * n for n in range(1, 5)] + [("x", "y")]
    print(json.dumps([{"tokens": t, "count": len(trees(t)), "trees": trees(t)}
                      for t in samples], indent=2))
