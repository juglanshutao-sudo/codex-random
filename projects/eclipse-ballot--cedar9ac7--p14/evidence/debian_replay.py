"""Regenerate a profile from aggregate counts or audit the official public tally sheet."""
from collections import Counter
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from eclipse import count, ledger, majority, strongest, rank_layers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tally-sheet", type=Path, help="Debian vote_003_tally.txt, processed without identities")
    parser.add_argument("--emit", action="store_true", help="write the reconstructed JSON profile to stdout")
    args = parser.parse_args()
    histogram = dict(line.split() for line in (HERE / "debian_histogram.tsv").read_text().splitlines())
    histogram = Counter({group: int(quantity) for group, quantity in histogram.items()})
    if args.tally_sheet:
        observed = Counter()
        for line in args.tally_sheet.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith("V:"):
                vote = line.split()[1]
                if not re.fullmatch("[1-3-]{3}", vote):
                    raise ValueError(f"invalid ranking code {vote!r}")
                observed[vote] += 1
        if observed != histogram:
            raise ValueError("published tally sheet differs from the aggregate histogram")
    names = ["Set maximum", "Allow extension", "Further discussion"]
    ballots = []
    for code, weight in sorted(histogram.items()):
        ranks = [[names[i] for i, rank in enumerate(code) if rank == level]
                 for level in sorted(set(code) - {"-"})]
        ballots.append({"weight": weight, "ranks": ranks})
    profile = {"candidates": names, "unranked": "last", "ballots": ballots}
    if args.emit:
        print(json.dumps(profile, ensure_ascii=False, indent=2))
        return
    assert profile == json.loads((HERE.parent / "examples/debian2021.json").read_text())
    total, matrix = count(profile)
    assert total == 208 and matrix == [[0,107,180],[82,0,188],[24,17,0]]
    result = ledger(profile, names[0], names[1])
    assert result["totals"] == {"forward": 107, "reverse": 82, "none": 19}
    winners = rank_layers(names, strongest(majority(matrix)))[0]
    assert winners == [names[0]]
    print("208 ballots, 20 observed ranking codes; official six off-diagonal counts matched.")
    print("Set maximum vs Allow extension: 107 forward + 82 reverse + 19 with no preference = 208.")
    print("Winning-votes winner:", winners[0])


if __name__ == "__main__":
    main()
