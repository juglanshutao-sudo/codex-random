"""Run deterministic study and preserve raw distances, comparisons and scripts."""

import argparse
from collections import Counter
import csv
from itertools import combinations, permutations, product
import json
from pathlib import Path
import random
import sys

from edit_graph import all_goal_distances, neighbors
from witness import CATEGORIES, dl, osa, rank, ranking_change

BASE = Path(__file__).resolve().parent


def write_csv(out, filename, columns, rows):
    with (out / filename).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def write_json(out, filename, data):
    (out / filename).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def audit_small_space(out, alphabet, max_length):
    words = ["".join(chars) for n in range(max_length + 1) for chars in product(alphabet, repeat=n)]
    all_rows, controls, census = [], [], []
    agreement_failures = 0
    control_failures = 0
    totals = Counter()
    for source in words:
        oracle = all_goal_distances(source, words, alphabet)
        scores = {}
        for target in words:
            a, b = osa(source, target), dl(source, target)
            scores[target] = (a, b)
            all_rows.append((source, target, a, b, oracle[target]))
            agreement_failures += b != oracle[target]
        for target in neighbors(source, alphabet):
            a, b = scores[target] if target in scores else (osa(source, target), dl(source, target))
            # The explicitly enumerated edge is itself a length-one certificate.
            controls.append((source, target, a, b, 1))
            control_failures += (a, b) != (1, 1)
        alternatives = [w for w in words if w != source]
        counts = Counter(ranking_change(scores[a], scores[b]) for a, b in combinations(alternatives, 2))
        totals.update(counts)
        census.append([source, len(alternatives), *[counts[k] for k in CATEGORIES]])
    write_csv(out, "exhaustive.csv", ("query", "candidate", "osa", "dl", "oracle"), all_rows)
    write_csv(out, "single_edits.csv", ("query", "candidate", "osa", "dl", "direct_edge"), controls)
    write_csv(out, "finite_rank_census.csv", ("query", "candidates", *CATEGORIES), census)
    return {
        "words": len(words), "ordered_pairs": len(all_rows), "oracle_mismatches": agreement_failures,
        "osa_dl_disagreements": sum(a != b for _, _, a, b, _ in all_rows),
        "single_edits": len(controls), "single_edit_failures": control_failures,
        "finite_rank_pairs": sum(totals.values()), "finite_rank_counts": {k: totals[k] for k in CATEGORIES},
        "supported_H1": not (agreement_failures or control_failures),
    }


def registered_cases(out, alphabet):
    motifs = []
    for x, y, z in permutations(alphabet, 3):
        query, target = x + y, y + z + x
        result = rank(query, [target], verify=True)
        motifs.append({"query": query, **result["candidates"][0]})
    reversal = json.loads((BASE / "examples/reversal.json").read_text(encoding="utf-8"))
    reversal = rank(reversal["query"], reversal["candidates"], verify=True)
    write_json(out, "registered_cases.json", {"motifs": motifs, "reversal": reversal})
    candidates = reversal["candidates"]
    return {
        "motifs": len(motifs),
        "supported_H2": all((r["osa"], r["dl"], r["oracle_agrees"]) == (3, 2, True) for r in motifs),
        "supported_H3": ([(r["osa"], r["dl"]) for r in candidates] == [(6, 4), (5, 5)]
                         and all(r["oracle_agrees"] for r in candidates)
                         and reversal["pairs"][0]["change"] == "strict_reversal"),
    }


def two_step_motifs(word, alphabet):
    """Transpose unequal neighbors, then insert a different symbol between them."""
    terms = set()
    for i, (a, b) in enumerate(zip(word, word[1:])):
        if a != b:
            for char in alphabet:
                if char not in (a, b):
                    terms.add(word[:i] + b + char + a + word[i + 2:])
    return sorted(terms)


def make_panels(settings):
    alphabet = settings["alphabet"]
    vocabulary = ["".join(chars) for size in range(settings["query_min_length"], settings["query_max_length"] + 1)
                  for chars in product(alphabet, repeat=size)]
    size = settings["panel_size"]
    for seed in settings["seeds"]:
        rng = random.Random(seed)
        for index in range(settings["paired_queries_per_seed"]):
            # Uniform length, then independent uniform characters, for each query.
            length = rng.randint(settings["query_min_length"], settings["query_max_length"])
            source = "".join(rng.choices(alphabet, k=length))
            neutral = [s for s in vocabulary if s != source]
            uniform = rng.sample(neutral, size)
            near = rng.sample(neighbors(source, alphabet), size // 4)
            motifs = two_step_motifs(source, alphabet)
            pool = [s for s in motifs if s not in near]
            compound = near + rng.sample(pool, min(size // 2, len(pool)))
            rest = [s for s in neutral if s not in compound]
            compound.extend(rng.sample(rest, size - len(compound)))
            for regime, candidates in (("uniform", uniform), ("compound", compound)):
                yield regime, seed, index, source, candidates


def run_panels(out, settings):
    score_rows, pair_rows = [], []
    groups = {key: {"panels": 0, "top_set_changed": 0, "counts": Counter()} for key in settings["regimes"]}
    for regime, seed, index, query, candidates in make_panels(settings):
        panel = f"{regime}-{seed}-{index:02d}"
        result = rank(query, candidates)
        group = groups[regime]
        group["panels"] += 1
        group["top_set_changed"] += set(result["winners"]["osa"]) != set(result["winners"]["dl"])
        for position, row in enumerate(result["candidates"]):
            score_rows.append((panel, seed, index, regime, query, position, row["candidate"], row["osa"], row["dl"]))
        for row in result["pairs"]:
            category = row["change"]
            group["counts"][category] += 1
            pair_rows.append((panel, row["left"], row["right"], category))
    write_csv(out, "panel_scores.csv", ("panel", "seed", "index", "regime", "query", "slot", "candidate", "osa", "dl"), score_rows)
    write_csv(out, "panel_pairs.csv", ("panel", "left", "right", "change"), pair_rows)
    for group in groups.values():
        counts = group["counts"]
        group["pairs"] = sum(counts.values())
        group["counts"] = {name: counts[name] for name in CATEGORIES}
    return groups


def separator_sensitivity(out):
    """Post-hoc intervention on the separator, retaining the five-x comparator."""
    rows = []
    for n in range(7):
        separator = "#" * n
        source = "ca" + separator + "fe"
        target = "abc" + separator + "edf"
        other = "xxxxx" + source[5:]
        a, b = osa(source, target), dl(source, target)
        c, d = osa(source, other), dl(source, other)
        rows.append([n, source, target, other, a, b, c, d, ranking_change((a, b), (c, d))])
    write_csv(out, "separator_sensitivity.csv",
              ("separators", "query", "motif", "distractor", "motif_osa", "motif_dl",
               "distractor_osa", "distractor_dl", "change"), rows)
    return {str(n): row[-1] for n, row in enumerate(rows)}


def run(out):
    protocol = json.loads((BASE / "protocol.json").read_text(encoding="utf-8"))
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError("output path must be a new or empty directory")
    out.mkdir(parents=True, exist_ok=True)
    summary = audit_small_space(out, protocol["exhaustive_alphabet"], protocol["exhaustive_max_length"])
    summary.update(registered_cases(out, protocol["exhaustive_alphabet"]))
    summary["panels"] = run_panels(out, protocol["panels"])
    summary["separator_sensitivity"] = separator_sensitivity(out)
    write_json(out, "summary.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new or empty results directory")
    args = parser.parse_args()
    try:
        summary = run(args.out)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return int(not all(summary[key] for key in ("supported_H1", "supported_H2", "supported_H3")))


if __name__ == "__main__":
    sys.exit(main())
