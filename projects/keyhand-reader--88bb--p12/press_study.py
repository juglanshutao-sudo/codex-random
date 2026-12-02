"""Replay a labelled human button-press dataset which has no released-key intervals."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import sys

import keyhand as kh

BLOB = "03175963dc492883ba451b2844653710020130c3"
LETTERS = list("ABCDEFGHIJ")


def read_rows(stream):
    records = []
    for i, row in enumerate(csv.reader(stream), 1):
        if len(row) != 5:
            raise ValueError(f"row {i}: expected four duration fields and one letter")
        symbol = row[-1].strip()
        if symbol not in LETTERS:
            raise ValueError(f"row {i}: unknown label")
        length = len(kh.ALPHABET[symbol])
        values = [float(t.strip()) for t in row[:-1]]
        if not all(kh.positive(t) for t in values[:length]) or any(t != 0 for t in values[length:]):
            raise ValueError(f"row {i}: invalid duration or misplaced padding")
        records.append((symbol, [t/1000 for t in values[:length]]))
    return records


def train_marks(rows):
    groups = {"dot": [], "dash": []}
    for letter, ms in rows:
        for value, k in zip(ms, kh.labels(letter)[::2], strict=True):
            groups[k].append(math.log(value))
    if not all(groups.values()):
        raise ValueError("training needs measured dot and dash examples")
    return {k: kh.distribution(logs) for k, logs in groups.items()}


def classify(params, ms, letters):
    choices = []
    for ch in letters:
        kinds = kh.labels(ch)[::2]
        if len(ms) != len(kinds):
            continue
        score = 0.0
        for k,x in zip(kinds,ms):
            p = params[k]
            z = (math.log(x) - p["mu"])/p["sigma"]
            score += kh.log_density(math.log(x), z, p["sigma"])
        choices.append({"text":ch, "log_likelihood":score})
    if not choices:
        return {"choices":[], "presses":[]}
    choices.sort(key=lambda x: (-x["log_likelihood"], x["text"]))
    best = choices[0]["log_likelihood"]
    norm = sum(math.exp(c["log_likelihood"] - best) for c in choices)
    for c in choices:
        c["share"] = math.exp(c["log_likelihood"] - best)/norm
    return {"choices":choices, "presses":[{"index":i, "ms":x, "class":k}
            for i,(x,k) in enumerate(zip(ms, kh.labels(choices[0]["text"])[::2]))]}


def study(data):
    digest = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    if digest != BLOB:
        raise ValueError(f"expected the documented upstream Git blob {BLOB}, received {digest}")
    rows = read_rows(io.StringIO(data.decode("utf-8")))
    # Deterministic within-letter holdout: every fifth recording, starting with the first.
    ordinals = {}
    train, test = [], []
    for i, (letter, ms) in enumerate(rows, 1):
        n = ordinals.get(letter, 0)
        if n % 5 == 0:
            test.append((i, letter, ms))
        else:
            train.append((letter, ms))
        ordinals[letter] = n + 1
    training_timings = {tuple(ms) for _, ms in train}
    if any(tuple(ms) in training_timings for _,_,ms in test):
        raise ValueError("duplicate timing vector across actual-data split")
    params = train_marks(train)
    unit = math.exp(statistics.fmean(math.log(x/kh.RATIOS[k])
                    for ch, ms in train for x,k in zip(ms,kh.labels(ch)[::2])))
    comparison = kh.fixed(unit)["classes"]
    hits = {"trained":0,"fixed":0}
    misses = []
    for row, expected, ms in test:
        for name, model in [("trained",params),("fixed",comparison)]:
            outcome = classify(model, ms, LETTERS)
            guess = outcome["choices"][0]["text"]
            hits[name] += guess == expected
            if guess != expected:
                misses.append({"model":name, "row":row, "expected":expected, "guess":guess})
    i, letter, ms = next(t for t in test if t[1] == "C")
    return {"source_blob":digest, "observed":"key-down durations (ms); no key-up gaps supplied",
            "train_records":len(train), "holdout_records":len(test), "correct":hits, "errors":misses,
            "fixed_unit_ms":unit, "classes":params,
            "observed_example":{"source_row":i, "label":letter, **classify(params, ms, LETTERS)}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", help="upstream CSV path or - for original bytes on stdin")
    args = parser.parse_args()
    try:
        data = sys.stdin.buffer.read() if args.csv == "-" else Path(args.csv).read_bytes()
        print(json.dumps(study(data), indent=2))
    except (OSError, ValueError) as err:
        parser.exit(2, f"press-study: {err}\n")
