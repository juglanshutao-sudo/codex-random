"""Check how much a single rotated scan grid can tell a puzzle editor."""
import json
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from census import scan_candidates
from corners import FACES, IDENTITY, InputIssue, State, decode

rng = Random(317)
counts = dict(samples=256, attempts=0, invisible=0, still_reachable=0,
              rejected=0, unique_state_recovery=0, ambiguous_states=0, original_missing=0)
for _ in range(counts["samples"]):
    pieces = list(IDENTITY)
    rng.shuffle(pieces)
    twists = [rng.randrange(3) for _ in range(7)]
    start = State(tuple(pieces), tuple(twists + [-sum(twists) % 3])).facelets()
    for face_index, face in enumerate(FACES):
        start_index = 4 * face_index
        block = start[start_index:start_index + 4]
        # Three direct permutations of the four photographed pixels, in row-major order.
        for perm in ((2, 0, 3, 1), (3, 2, 1, 0), (1, 3, 0, 2)):
            counts["attempts"] += 1
            rolled = "".join(block[i] for i in perm)
            damaged = start[:start_index] + rolled + start[start_index + 4:]
            if damaged == start:
                counts["invisible"] += 1
                continue
            try:
                decode(damaged)
            except InputIssue:
                counts["rejected"] += 1
            else:
                counts["still_reachable"] += 1
                continue
            states = {item["facelets"] for item in scan_candidates(damaged)}
            if start not in states:
                counts["original_missing"] += 1
            elif len(states) == 1:
                counts["unique_state_recovery"] += 1
            else:
                counts["ambiguous_states"] += 1
print(json.dumps(counts, indent=2))
if counts["original_missing"]:
    sys.exit(1)
