"""V0 hand fixture: enumerate all eliminations and check merging and active-majority."""
import json
from fractions import Fraction
from pathlib import Path

p = json.loads((Path(__file__).resolve().parents[1] / 'examples/garden.json').read_text())
rows = [(Fraction(b['weight']), b['rank']) for b in p['ballots']]
outcomes = {}

def visit(active, eliminated):
    count = {c: Fraction() for c in active}
    exhausted = Fraction()
    for weight, ranking in rows:
        choice = next((c for c in ranking if c in active), None)
        if choice is None:
            exhausted += weight
        else:
            count[choice] += weight
    print('removed', eliminated, 'votes', {c: str(v) for c,v in count.items()}, 'exhausted', str(exhausted))
    assert sum(count.values()) + exhausted == Fraction(23, 6)
    for c, w in count.items():
        if 2*w > sum(count.values()):
            outcomes[eliminated] = c
            return
    for c in active:
        if count[c] == min(count.values()):
            visit([x for x in active if x != c], eliminated + (c,))

visit(p['candidates'], ())
assert outcomes == {('Ash',): 'Elm', ('Oak',): 'Ash'}
print('expected two different winners; exact mass conserved in all three states')
