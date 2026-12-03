"""Literal enumeration for a hand-worked two-cue score, independent of the planner."""
import json
from pathlib import Path
base = Path(__file__).parent
s = json.loads((base / 'v0-input.json').read_text())
occupied = {(tick, hand) for tick in range(*s['block_ticks']) for hand in ('L', 'R')}
answers = []
for low, high in s['windows']:
    fits = []
    for hit in range(low, high + 1):
        for hand in ('L', 'R'):
            slots = {(tick, hand) for tick in range(hit-s['answer_setup'], hit+s['answer_sound']+s['answer_return'])}
            if not (occupied & slots):
                fits.append([hit, hand])
    answers.append(fits)
assert answers == [[], [[9, 'L'], [9, 'R']]]
print(json.dumps(answers))
