"""Separate rank/key width, word identity, order and tie policy on matched data."""
import argparse
import csv
import json
import random
from itertools import groupby
from pathlib import Path
from statistics import mean

from fingerprint import digest, index, match, span_evidence
from study import N, K, W, RATES, sentence

NAMES = ("the", "ink", "oak", "bell", "lantern", "tide")


def write_csv(path, rows):
    with path.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows, keys, fields):
    def sort_key(row):
        return tuple(row[k] for k in keys)
    result = []
    for key, group in groupby(sorted(rows, key=sort_key), key=sort_key):
        group = list(group)
        row = dict(zip(keys, key))
        row["observations"] = len(group)
        row.update({f: mean(x[f] for x in group) for f in fields})
        result.append(row)
    return result


def measure(left, right, method, select_bits, join_bits):
    a, b = [index(words, K, W, select_bits, method, join_bits=join_bits) for words in (left, right)]
    result = match(a, b, 0, counters=True)
    assert result["candidates"] == result["verified"] + result["false_collisions"]
    return {
        "anchors_per_1000": 500 * (len(a.selected) + len(b.selected)) / N,
        "candidates": result["candidates"],
        "verified": result["verified"],
        "collisions": result["false_collisions"],
        "shared_buckets": result["group_work"]["shared_join_buckets"],
        "gram_lookups": result["group_work"]["gram_lookups_in_shared_buckets"],
    }


def run_controls(out):
    out.mkdir()
    widths, names, injections = [], [], []
    for seed in range(16):
        for rate in RATES:
            left, right = (sentence(2 * seed + side, rate) for side in (0, 1))
            for method in ("winnow", "robust"):
                for select_bits in (8, 64):
                    measures = []
                    for join_bits in (8, 64):
                        data = measure(left, right, method, select_bits, join_bits)
                        measures.append(data)
                        widths.append(dict(seed=seed, probability=rate, method=method,
                                           select_bits=select_bits, join_bits=join_bits, **data))
                    assert measures[0]["verified"] == measures[1]["verified"]
                    assert measures[0]["anchors_per_1000"] == measures[1]["anchors_per_1000"]
            if rate == .5:
                for name in NAMES:
                    samples = [[name if t == "the" else t for t in doc] for doc in (left, right)]
                    names.append(dict(seed=seed, name=name, rank_fraction=digest((name,)*3,64)/2**64,
                                      **measure(*samples, "winnow", 64, 64)))

    vocab = ("ash", "ink", "tide", "blue")
    for seed in range(32):
        rng = random.Random(74000 + seed)
        starts = [rng.randrange(8) for _ in range(2)]
        prefixes = [rng.choices(vocab, k=n) for n in starts]
        suffixes = [rng.choices(vocab, k=8) for _ in starts]
        full_phrase = rng.choices(vocab, k=8)
        for length in (6, 7, 8):
            docs = [p + full_phrase[:length] + s for p,s in zip(prefixes, suffixes)]
            for method in ("winnow", "robust", "periodic", "threshold"):
                for bits in (1, 64):
                    a,b = [index(doc, 3, 5, bits, method, join_bits=64) for doc in docs]
                    hit = span_evidence(a,b,*starts,length,3)
                    aligned = bool(hit["relative_anchors"])
                    injections.append(dict(seed=seed, length=length, method=method, select_bits=bits,
                            left_start=starts[0],right_start=starts[1],aligned=int(aligned),
                            shared_rank=int(hit["same_selection_value"]),shared_gram=int(hit["same_gram"])))
                    if length >= 7 and method in ("winnow", "robust"):
                        assert hit["same_selection_value"]
                        if method == "winnow":
                            assert aligned

    columns = ("anchors_per_1000","candidates","verified","collisions","shared_buckets","gram_lookups")
    for label, rows, keys, fields in (
        ("widths",widths,("probability","method","select_bits","join_bits"),columns),
        ("names",names,("name",),("rank_fraction",*columns)),
        ("injection",injections,("length","method","select_bits"),("aligned","shared_rank","shared_gram")),
    ):
        write_csv(out/f"{label}-raw.csv",rows)
        write_csv(out/f"{label}-means.csv",summarize(rows,keys,fields))

    words = [f"unit{i}" for i in range(1024)]
    ordered = sorted(words, key=lambda t:digest((t,),64))
    assert len({digest((t,),64) for t in words}) == len(words)
    orders = []
    for label, sequence in (("increasing",ordered),("decreasing",ordered[::-1]),
                            ("shuffled",random.Random(44843).sample(words,len(words)))):
        idx = index(sequence,1,7)
        orders.append(dict(order=label,k=1,w=7,n=len(words),anchors=len(idx.selected),
                           density=len(idx.selected)/len(words)))
    write_csv(out/"order.csv",orders)

    examples = {}
    for method in ("winnow","robust"):
        idx = index(["x"] * 12,2,3,64,method)
        examples[method] = dict(selected=idx.selected,windows=idx.windows,
                                joined=match(idx,idx,0,counters=True),
                                span=span_evidence(idx,idx,0,1,4,2))
    docs = ("ash ash ash ash ink ash","ash ash ink ash ash ash")
    a,b = [index(doc.split(),2,3,1,"robust",join_bits=64) for doc in docs]
    examples["robust_selection_collision"] = dict(docs=docs,starts=[2,0],length=4,
                        selected=[a.selected,b.selected], span=span_evidence(a,b,2,0,4,2))
    with (out/"witnesses.json").open("x") as f:
        json.dump(examples,f,indent=2)
        f.write("\n")
    print(f"{len(widths)} width rows, {len(names)} word rows, {len(injections)} injection rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True, help="new output directory")
    args = parser.parse_args()
    try:
        run_controls(args.out)
    except OSError as err:
        parser.exit(2, f"controls: {err}\n")
