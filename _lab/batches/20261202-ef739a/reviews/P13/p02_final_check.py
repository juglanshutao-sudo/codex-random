"""From a P13 snapshot, run with PYTHONPATH=. python /path/to/p02_final_check.py."""
import itertools
import json
from math import comb
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

from catalog import Catalog


def present(word, stream):
    # Index combinations are a direct definition of a scattered subsequence.
    return any(tuple(stream[i] for i in choice) == word
               for choice in itertools.combinations(range(len(stream)), len(word)))


def brute(alpha, stream):
    for length in range(1, len(stream) + 2):
        missing = [w for w in itertools.product(alpha, repeat=length) if not present(w, stream)]
        if missing:
            return missing


rng = random.Random(407)
small_ranks = 0
for size in (1, 2, 3, 4):
    for _ in range(80):
        alpha = rng.sample(["x", "xy", "é", "e\u0301", " ", "🇭🇺"], size)
        stream = rng.choices(alpha, k=rng.randrange(13))
        catalog = Catalog(dict(alphabet=alpha, stream=stream))
        missing = brute(alpha, stream)
        assert len(missing) == catalog.count[0]
        for rank, word in enumerate(missing, start=1):
            assert catalog.select(rank)["absent"] == list(word)
            assert catalog.locate(list(word)) == rank
        small_ranks += len(missing)
print(f"320 independent cases; {small_ranks} ranked words match brute index combinations")


def periodic_select(alpha, cycle, length, rank):
    # A word absent from (one permutation)**(length-1) with this length
    # is weakly decreasing in cycle position. Count remaining weakly
    # decreasing suffixes with stars and bars, in caller-defined letter order.
    top = len(cycle) - 1
    word = []
    for remaining in reversed(range(length)):
        for letter in alpha:
            pos = cycle.index(letter)
            if pos > top:
                continue
            width = comb(remaining + pos, pos)
            if rank <= width:
                top = pos
                word.append(letter)
                break
            rank -= width
        else:
            raise AssertionError("rank out of range")
    return word


alpha = ["xy", "x", "é", "e\u0301", "🇭🇺", "b", "B"]
cycle = alpha[2:] + alpha[:2]
length = 61
catalog = Catalog(dict(alphabet=alpha, stream=cycle * (length - 1)))
count = comb(length + len(alpha) - 1, len(alpha) - 1)
assert catalog.count[0] == count and catalog.length[0] == length
for rank in [1, count, count // 2] + rng.sample(range(1, count + 1), 50):
    word = periodic_select(alpha, cycle, length, rank)
    assert catalog.select(rank)["absent"] == word
    assert catalog.locate(word) == rank
print(f"53 ranks match independent binomial unranking; length={length}, total={count}")


def fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


with TemporaryDirectory() as scratch:
    path = Path(scratch, "game.json")
    word_path = Path(scratch, "word.json")
    copies = 1500
    path.write_text(json.dumps(dict(alphabet="ab", stream="abba" * copies)))
    count = fib(2 * copies + 3)
    def cli(*args):
        return subprocess.run([sys.executable, "-B", "catalog.py", str(path), *args],
                              capture_output=True, text=True)
    raw = cli("--rank", hex(count))
    assert raw.returncode == 0, raw.stderr
    output = json.loads(raw.stdout)
    assert output["rank"] == output["count"] == hex(count)
    assert len(output["witness"]) == 2 * copies + 1
    word_path.write_text(json.dumps(output["witness"]))
    back = cli("--locate", str(word_path))
    assert back.returncode == 0 and json.loads(back.stdout) == output
    for invalid in ("0", hex(count + 1)):
        bad = cli("--rank", invalid)
        assert bad.returncode == 2 and "rank must lie" in bad.stderr
    print(f"hex CLI select/locate last rank and both invalid endpoints passed; {count.bit_length()} bits")
