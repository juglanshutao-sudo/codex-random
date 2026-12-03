"""Compare a pinned CMUdict sample with position-frequency-matched spelling controls."""
import argparse
from collections import Counter, defaultdict
import csv
import gc
from hashlib import sha256
import json
from pathlib import Path
import platform
import random
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from automata import Index, encode, minimal, trie
from oracle import audit
from sample_cmudict import DATA


def counted_columns(words):
    return Counter((len(word), i, letter) for word in words for i, letter in enumerate(word))


def matched_words(words, seed):
    """Shuffle letters by swaps within (word length, position), retaining unique keys."""
    rng = random.Random(seed)
    bins = defaultdict(list)
    for word in words:
        bins[len(word)].append(word)
    output = []
    swaps = 0
    for length, group in sorted(bins.items()):
        known = set(group)
        n = len(group)
        for _ in range(12 * n * length):
            a, b, pos = rng.randrange(n), rng.randrange(n), rng.randrange(length)
            x, y = group[a], group[b]
            if x[pos] == y[pos]:
                continue
            changed_x = x[:pos] + y[pos:pos + 1] + x[pos + 1:]
            changed_y = y[:pos] + x[pos:pos + 1] + y[pos + 1:]
            if changed_x in known or changed_y in known:
                continue
            known.remove(x)
            known.remove(y)
            known.update((changed_x, changed_y))
            group[a], group[b] = changed_x, changed_y
            swaps += 1
        output.extend(group)
    return sorted(output), swaps


def workloads(words):
    known = set(words)
    queries = list(words)
    for word in words:
        for i in range(len(word) - 1, -1, -1):
            for delta in range(1, 26):
                new_letter = (word[i] - 97 + delta) % 26 + 97
                candidate = word[:i] + bytes([new_letter]) + word[i + 1:]
                if candidate not in known:
                    break
            else:
                continue
            queries.append(candidate)
            break
        else:
            raise ValueError("no one-letter miss for " + repr(word))
    random.Random(514).shuffle(queries)
    return queries, [word in known for word in queries]


def profile(words, queries, answers, path, kind, check):
    builder = {"trie": trie, "dfa": minimal}[kind]
    gc.collect()
    start = perf_counter_ns()
    path.write_bytes(encode(builder(words)))
    built = perf_counter_ns()
    image = path.read_bytes()
    index = Index(image)
    opened = perf_counter_ns()
    observed = [index.contains(q) for q in queries]
    queried = perf_counter_ns()
    if observed != answers:
        raise ValueError(f"{kind} lookup disagrees with input set")
    if check:
        audit(index, words, require_minimal=kind == "dfa")
    return (dict(states=len(index.nodes), edges=index.edge_count, bytes=path.stat().st_size,
                 index_sha256=sha256(image).hexdigest()),
            dict(build_write_ns=built - start, read_validate_ns=opened - built,
                 query_batch_ns=queried - opened))


def csv_output(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(output, repeats=5):
    if repeats < 1:
        raise ValueError("repeats must be positive")
    if output.exists():
        raise ValueError("choose a new output directory")
    manifest = json.loads((DATA / "SOURCE.json").read_text())
    raw = (DATA / "cmudict-8192.txt").read_bytes()
    if sha256(raw).hexdigest() != manifest["sample_sha256"]:
        raise ValueError("sample digest changed")
    original = raw.splitlines()
    known = set(original)
    if original != sorted(known) or len(known) != manifest["sample"]:
        raise ValueError("sample is not the declared sorted dictionary")
    columns = counted_columns(original)
    metrics, timings = [], []
    with TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp)
        for seed in (None, 11, 29, 47):
            words, swaps = (original, 0) if seed is None else matched_words(original, seed)
            if len(set(words)) != len(known) or counted_columns(words) != columns:
                raise ValueError("control failed uniqueness, length or per-position frequency match")
            name = "cmudict" if seed is None else f"matched-{seed}"
            queries, answers = workloads(words)
            row = dict(corpus=name, words=len(words), input_key_bytes=sum(map(len, words)),
                       corpus_sha256=sha256(b"\n".join(words) + b"\n").hexdigest(),
                       retained_original_keys=len(known.intersection(words)), accepted_swaps=swaps,
                       lookups=len(queries), hits=sum(answers), distinct_misses=len(set(queries) - set(words)),
                       queries_sha256=sha256(b"\n".join(queries) + b"\n").hexdigest())
            reference = {}
            for rep in range(1, repeats + 1):
                order = ("trie", "dfa") if rep % 2 else ("dfa", "trie")
                for ordinal, kind in enumerate(order, 1):
                    size, elapsed = profile(words, queries, answers, work / (kind + ".lxr"), kind, rep == 1)
                    if kind in reference and size != reference[kind]:
                        raise ValueError("repetition changed index bytes")
                    reference[kind] = size
                    timings.append(dict(corpus=name, repetition=rep, ordinal=ordinal, index=kind, **elapsed))
            for kind in ("trie", "dfa"):
                row.update({f"{kind}_{k}": v for k, v in reference[kind].items()})
                row[kind + "_bytes_per_word"] = round(reference[kind]["bytes"] / len(words), 6)
            row["bytes_saved_pct"] = round(100 * (1 - row["dfa_bytes"] / row["trie_bytes"]), 6)
            metrics.append(row)
        result = work / "result"
        result.mkdir()
        csv_output(result / "files.csv", metrics)
        csv_output(result / "timings.csv", timings)
        environment = dict(python=sys.version.split()[0], implementation=platform.python_implementation(),
                           system=platform.system(), machine=platform.machine(), repetitions=repeats,
                           timer="perf_counter_ns", io="read after write; OS cache uncontrolled")
        (result / "environment.json").write_text(json.dumps(environment, indent=2) + "\n")
        result.rename(output)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for sizes, raw timings and environment")
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    try:
        for row in run(args.output, args.repeats):
            print(f"{row['corpus']:11}  {row['trie_bytes']:7} trie bytes  {row['dfa_bytes']:7} DFA bytes  "
                  f"{row['bytes_saved_pct']:.2f}% saved  {row['hits']}/{row['lookups']} hits")
    except (ValueError, OSError) as exc:
        sys.exit(f"real_study: {exc}")
