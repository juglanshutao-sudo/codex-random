"""Independently check every shortest word of small streams and long two-letter families."""
import argparse
import csv
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from catalog import Catalog, integer_text
from study import oracle


def run(out):
    out.mkdir(exist_ok=True, parents=True)
    groups = []
    with (out / "ranks.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(("alphabet","stream","shortest_length","rank","witness","inverse_rank"))
        for alphabet, cap in (("ba",10),("cba",6)):
            total = ranks = 0
            for n in range(cap+1):
                for symbols in product(alphabet, repeat=n):
                    stream = "".join(symbols)
                    c = Catalog(dict(alphabet=alphabet,stream=stream))
                    k, words = oracle(alphabet, stream)
                    assert c.count[0] == len(words) and c.length[0] == k+1
                    for r, w in enumerate(words,1):
                        proof = c.select(r)
                        assert "".join(proof["absent"]) == w and c.locate(w) == r
                        writer.writerow((alphabet, stream, k+1, r, w, r))
                    total += 1
                    ranks += len(words)
            groups.append(dict(alphabet=alphabet, inputs=total, ranks=ranks))
    large = []
    for pattern, copies in (("ab",8192),("abba",3072)):
        c = Catalog(dict(alphabet="ab",stream=pattern*copies))
        # An arch containing two distinct letters consumes at least one symbol.
        # An absent request of length k+1 forbids each arch's ordered two-letter pair
        # at its corresponding adjacent request positions. Count by last symbol.
        ending_a, ending_b = 1, 1
        for i in range(0, len(c.stream), 2):
            if c.stream[i] == "a":
                ending_a += ending_b
            else:
                ending_b += ending_a
        count = ending_a + ending_b
        assert c.count[0] == count and c.length[0] == len(c.stream)//2 + 1
        samples = []
        for rank in (1,(count+1)//2,count):
            word = c.select(rank)["absent"]
            assert c.locate(word) == rank
            if pattern == "ab":
                assert "".join(word) == "b"*(rank-1) + "a"*(len(word)-rank+1)
            samples.append(dict(rank=integer_text(rank), witness_sha256=sha256(
                "".join(word).encode("utf-8")).hexdigest()))
        large.append(dict(pattern=pattern,copies=copies,length=len(c.stream),
                          shortest_length=c.length[0],count=integer_text(count),
                          count_bits=count.bit_length(),samples=samples))
    result = dict(exhaustive=groups,long_inputs=large)
    (out/"summary.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    return groups


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    print(run(parser.parse_args().out))
