"""Independently verify a cut report against the original numbered block design."""
import argparse
from itertools import combinations
import json


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reachable(blocks, removed, source):
    reached = {source}
    previous_size = -1
    while len(reached) != previous_size:
        previous_size = len(reached)
        for b, group in blocks.items():
            if b not in removed and reached.intersection(group):
                reached.update(group)
    return reached


def check_certificate(treatments, blocks, cert):
    source, target = cert["pair"]
    require(source != target and source in treatments and target in treatments, "invalid pair")
    k = cert["minimum_lost_blocks"]
    require(type(k) is int and k >= 0, "invalid loss count")
    require(cert["guaranteed_survivable_losses"] == (k - 1 if k else None), "survivable count")
    cut = cert["cut_blocks"]
    require(len(cut) == len(set(cut)) == k and set(cut) <= blocks.keys(), "invalid cut")
    reached = reachable(blocks, cut, source)
    require(target not in reached, "reported cut leaves target reachable")
    require(cert["reachable_after_cut"] == [t for t in treatments if t in reached], "reachable labels")
    paths = cert["block_disjoint_paths"]
    require(len(paths) == k, "wrong path count")
    used = set()
    for path in paths:
        steps, via = path["treatments"], path["blocks"]
        require(steps and steps[0] == source and steps[-1] == target, "path endpoints")
        require(len(steps) == len(via) + 1, "path length")
        for a, b, c in zip(steps, via, steps[1:]):
            require(b in blocks and a != c and {a, c} <= set(blocks[b]), "invalid incidence")
            require(b not in used, "paths reuse a block")
            used.add(b)


def verify(design, report, swap=None):
    treatments = design["treatments"]
    blocks = {b: list(v) for b, v in design["blocks"].items()}
    if swap:
        a, x, b, y = swap
        require(a != b and x != y and x not in blocks[b] and y not in blocks[a], "invalid swap")
        i, j = blocks[a].index(x), blocks[b].index(y)
        blocks[a][i], blocks[b][j] = y, x
    require(report["blocks"] == blocks, "report differs from supplied design and swap")
    selected = report["cut_certificate"]
    require(report["selected_pair"] == selected["pair"], "selected pair differs")
    check_certificate(treatments, blocks, selected)
    global_fields = {"all_pair_certificates", "design_breakdown_number", "most_vulnerable_pairs"}
    present = global_fields.intersection(report)
    if not present:
        return 1
    missing = sorted(global_fields - present)
    require(not missing, "incomplete global report; missing " + ", ".join(missing))
    certs = report["all_pair_certificates"]
    require([tuple(c["pair"]) for c in certs] == list(combinations(treatments, 2)), "pair coverage")
    for cert in certs:
        check_certificate(treatments, blocks, cert)
    weakest = min(c["minimum_lost_blocks"] for c in certs)
    breakdown = report["design_breakdown_number"]
    require(type(breakdown) is int and breakdown == weakest, "overall breakdown")
    require(report["most_vulnerable_pairs"] == [c["pair"] for c in certs if c["minimum_lost_blocks"] == weakest],
            "weakest pairs")
    return len(certs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design")
    parser.add_argument("report")
    parser.add_argument("--swap", nargs=4)
    args = parser.parse_args()
    try:
        with open(args.design, encoding="utf-8") as stream:
            design = json.load(stream)
        with open(args.report, encoding="utf-8") as stream:
            report = json.load(stream)
        count = verify(design, report, args.swap)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, f"verification failed: {exc}\n")
    print(f"Verified {count} treatment pair(s): disconnecting cuts and block-disjoint paths.")


if __name__ == "__main__":
    main()
