"""Replayable independent certificates for the small cycle fixtures."""
import json
from pathlib import Path
from oracle import blocking_pairs, perfect_pairings

here = Path(__file__).resolve().parent
for sample in ("even-cycle", "odd-cycles"):
    profile = json.loads((here / "samples" / (sample + ".json")).read_text())
    for pairs in perfect_pairings(sorted(profile)):
        blocks = blocking_pairs(profile, pairs)
        print(json.dumps({"sample": sample, "pairs": pairs, "first_block": next(iter(blocks), None)}))
