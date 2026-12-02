"""Reproduce the frozen SL-1 finite trial and exhaustive parser checks."""
import argparse
import csv
import json
import random
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path

from oracle import oracle_delay
from splice import Code, channel, read, trace


HORIZON = 12
HERE = Path(__file__).resolve().parent


def pick(rng, values):
    ticket = rng.randrange(sum(weight for _, weight in values))
    for item, weight in values:
        if ticket < weight:
            return item
        ticket -= weight
    raise AssertionError("weighted draws must exhaust all tickets")


def draw_case(seed, weights, book):
    rng = random.Random(seed)
    pairs = [((s, i), w) for s, w in weights.items() for i in range(len(book.words[s]))]
    symbol, offset = pick(rng, pairs)
    return [symbol] + [pick(rng, list(weights.items())) for _ in range(32)], offset


def complemented(book):
    table = str.maketrans("01", "10")
    return Code({s: word.translate(table) for s, word in book.words.items()})


def rows_for_trial(weights, books):
    rows = []
    complements = {k: complemented(b) for k, b in books.items()}
    for seed in range(18000, 20048):
        message, drop = draw_case(seed, weights, books["L"])
        row = {"seed": seed, "message": "".join(message), "drop": drop}
        for name, book in books.items():
            t = trace(book, message, drop, HORIZON)
            assert t["available_followup"] == HORIZON
            assert book.scan(t["clean_bits"])[0] == message
            assert trace(complements[name], message, drop, HORIZON)["delay"] == t["delay"]
            row[name] = t["delay"]
            row[name + "_censor"] = t["censor"]
            row["followup"] = t["available_followup"]
        rows.append(row)
    return rows


def small_checks(books):
    rows = []
    complements = {k: complemented(b) for k, b in books.items()}
    for message_tuple in product("ABCD", repeat=4):
        message = list(message_tuple)
        n = sum(len(books["L"].words[s]) for s in message)
        for drop in range(n):
            for name, book in books.items():
                t = trace(book, message, drop, HORIZON)
                ref = oracle_delay(book.words, message, drop, HORIZON)
                assert t["delay"] == ref, (name, message, drop, ref, t)
                assert book.scan(t["clean_bits"])[0] == message
                assert trace(complements[name], message, drop, HORIZON)["delay"] == ref
                rows.append({"message": "".join(message), "drop": drop, "book": name,
                             "delay": t["delay"], "oracle": ref,
                             "followup": t["available_followup"], "censor": t["censor"]})
    return rows


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def metrics(rows):
    n = len(rows)
    stats = {}
    tails = []
    for name in ["L", "M"]:
        lags = [r[name] for r in rows]
        for h in range(HORIZON + 1):
            tails.append({"book": name, "h": h, "unrecovered": sum(
                t is None or t > h for t in lags), "pairs": n})
        cap = sum(HORIZON if t is None else t for t in lags)
        stats[name] = {"tail4": sum(t is None or t > 4 for t in lags),
                       "censored12": lags.count(None), "capped_sum": cap,
                       "capped_mean": str(Fraction(cap, n))}
    difference = stats["M"]["capped_sum"] - stats["L"]["capped_sum"]
    outcomes = Counter()
    for r in rows:
        a, b = (HORIZON if r[name] is None else r[name] for name in ("L", "M"))
        outcomes["L_faster" if a < b else "M_faster" if b < a else "tied_at_cap"] += 1
    return {"pairs": n, "books": stats,
            "H1_supported": 20 * abs(stats["L"]["tail4"] - stats["M"]["tail4"]) > n,
            "H2_supported": 4 * difference > n, "M_minus_L_capped_mean": str(Fraction(difference, n)),
            "paired_capped_comparison": dict(outcomes)}, tails


def run(output):
    weights, books = channel(read(HERE / "examples/channel.json"))
    small = small_checks(books)
    sample = rows_for_trial(weights, books)
    result, tails = metrics(sample)
    result["exhaustive"] = {"messages": 256, "book_deletion_cases": len(small),
                            "oracle_disagreements": 0, "censored_at_eof": sum(
                                r["censor"] == "eof" for r in small)}
    output.mkdir(parents=True, exist_ok=True)
    for name, rows in [("paired", sample), ("exhaustive", small), ("survival", tails)]:
        write_csv(output / (name + ".csv"), rows)
    (output / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True, help="directory for deterministic CSV and JSON")
    print(json.dumps(run(p.parse_args().out), indent=2))
