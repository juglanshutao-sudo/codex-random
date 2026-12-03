"""Exercise actual save-file versions, stable volume identifiers and cross-volume edges."""
import json
from pathlib import Path
from engine import GameError, initial, play, routes
from cases import CASES, RULESET, VOLUMES, public_case

root = Path(__file__).resolve().parent
for c in CASES:
    volumes = VOLUMES[c["id"]]
    assert set(volumes.values()) == set(routes(c))
    assert public_case(c)["volumes"] == list(volumes)
    assert "truth" not in public_case(c)
    legacy = {"version": 1, "case": c["id"], "events": [{"kind": "hint"}]}
    first = next(iter(volumes))
    assert volumes[first] == c["truth"]
    assert play(c, legacy) == play(c, dict(initial(c, first), events=legacy["events"]))
    # Event by event, all receipts in a reloaded volume must still follow that volume.
    for volume, route in volumes.items():
        tape = initial(c, volume)
        tape["events"].append({"kind": "open", "clue": 0})
        observed = play(c, tape)
        assert observed["volume"] == volume and observed["ruleset"] == RULESET
        assert play(c, json.loads(json.dumps(tape))) == observed
    for bad in (dict(initial(c), volume=None), dict(initial(c), volume="no-such-volume"),
                dict(initial(c), ruleset="unknown"), dict(initial(c), version=3),
                dict(initial(c), volume=[])):
        try:
            play(c, bad)
        except GameError:
            pass
        else:
            raise AssertionError("Unknown edition accepted")
    print(f"{c['id']}: {len(volumes)} distinct accessible manuscripts; legacy files preserve canonical manuscript {first}; malformed identifiers rejected.")
old = json.loads((root / "reviews/play-evidence/v1-tide-finished.json").read_text())
state = play(CASES[1], old)
assert state["volume"] == "T41" and state["verdict"]["won"]
# Using a manuscript T41 judgment on T58 must fail.
competing = dict(initial(CASES[1], "T58"), events=old["events"])
assert not play(CASES[1], competing)["verdict"]["won"]
print("Independent reviewer's V1 save remains a T41 win; the same signature on T58 loses. PASS")
