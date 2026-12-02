"""Recompute the fixed exhaustive study and its independent powerset oracle."""
import argparse
import csv
from itertools import product
import json
from pathlib import Path
from ribbon import analyze, verify


def oracle(alphabet, stream):
    present = {""}
    for symbol in stream:
        present.update({prefix + symbol for prefix in present})
    for length in range(1, len(stream) + 2):
        missing = ["".join(w) for w in product(alphabet, repeat=length)
                   if "".join(w) not in present]
        if missing:
            return length - 1, missing


def study(out):
    out.mkdir(parents=True, exist_ok=True)
    counts = {}
    with (out / "cases.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("alphabet","stream","index","frequency_bound","witness",
                         "oracle_index","first_absent","shortest_count","verified"))
        for alphabet, cap in (("ab", 10), ("abc", 6)):
            total = incorrect = loose = nonlex = 0
            for length in range(cap + 1):
                for symbols in product(alphabet, repeat=length):
                    stream = "".join(symbols)
                    data = {"alphabet": alphabet, "stream": stream}
                    cert = analyze(data)
                    verify(data, cert)
                    index, shortest = oracle(alphabet, stream)
                    witness = "".join(cert["absent"])
                    freq = min(stream.count(c) for c in alphabet)
                    ok = index == cert["index"] and witness in shortest
                    writer.writerow((alphabet,stream,cert["index"],freq,witness,index,
                                     shortest[0],len(shortest),int(ok)))
                    total += 1
                    incorrect += not ok
                    loose += freq != index
                    nonlex += witness != shortest[0]
            counts[alphabet] = dict(max_length=cap, inputs=total, errors=incorrect,
                                    frequency_overestimates=loose, nonlex_witnesses=nonlex)
    (out / "summary.json").write_text(json.dumps(counts, indent=2)+"\n", encoding="utf-8")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.out), indent=2))
