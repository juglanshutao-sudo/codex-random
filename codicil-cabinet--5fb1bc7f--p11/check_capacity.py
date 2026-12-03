"""Independent checks for the full V1 notebook reported by the play reviewer."""
from cases import CASES
from engine import GameError, play

case = CASES[0]
notes = [{"kind": "mark", "route": "AA"}] * 1500
file = {"case": "watch", "version": 1, "events": notes}
assert play(case, file)["left"] == 2
assert play(case, file)["crossed"] == []
print("Accepted reviewer input: 1,500 reversible AA notes, two stamps left.", flush=True)
ending = [{"kind": "open", "clue": 0}, {"kind": "open", "clue": 1},
          {"kind": "verdict", "route": "BA", "owners": [1, 2, 2]}]
full = play(case, dict(file, events=notes + ending))
assert full["verdict"]["won"] and full["left"] == 0
assert full["transcript"][:1500] == play(case, file)["transcript"]
assert len(full["transcript"]) == 1503
for illegal in (notes + [{"kind": "hint"}], notes + ending + [{"kind": "open", "clue": 2}]):
    try:
        play(case, dict(file, events=illegal))
    except GameError as e:
        print("Rejected invalid continuation:", e)
    else:
        raise AssertionError("Invalid continuation accepted")
print("All 1,500 old frames intact; two investigations and a final verdict fit. PASS")
