"""For each original single-exchange neighbor, brute-force all whole-block losses."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from blockcut import cut_report
from verify_cut import check_certificate


def components(treatments, groups):
    parts = [{t} for t in treatments]
    for group in groups:
        touching = [p for p in parts if p.intersection(group)]
        combined = set(group).union(*touching)
        parts = [p for p in parts if not p.intersection(group)] + [combined]
    return parts


with open(ROOT / "evidence/frontier.json", encoding="utf-8") as stream:
    candidates = json.load(stream)
treatments = list("ABCDEF")
designs = Counter()
actions = Counter()
compared = 0
subsets = 0
for item in candidates["outcomes"]:
    blocks = item["blocks"]
    pairs = list(combinations(treatments, 2))
    brute = {}
    for k in range(len(blocks) + 1):
        for lost in combinations(blocks, k):
            subsets += 1
            groups = components(treatments, [members for b, members in blocks.items() if b not in lost])
            for p in pairs:
                if p not in brute and not any(set(p) <= component for component in groups):
                    brute[p] = k

    result = cut_report(treatments, blocks, ("A", "D"), all_pairs=True)
    for cert in result["all_pair_certificates"]:
        compared += 1
        check_certificate(treatments, blocks, cert)
        assert brute[tuple(cert["pair"])] == cert["minimum_lost_blocks"]
    breakdown = min(brute.values())
    assert breakdown == result["design_breakdown_number"]
    assert (breakdown > 1) == item["robust"]
    designs[breakdown] += 1
    actions[breakdown] += item["action_count"]
print(f"{len(candidates['outcomes'])} designs, {subsets} complete block-loss subsets, {compared} pair certificates")
for breakdown in sorted(designs):
    print(f"design breakdown {breakdown}: {designs[breakdown]} distinct designs, {actions[breakdown]} slot actions")
