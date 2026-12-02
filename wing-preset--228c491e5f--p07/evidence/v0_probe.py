"""Independent tiny oracle for the bad drop and a runner's repair."""
from itertools import permutations

baseline = [('Q1','K1','L','Ana'), ('Q2','K1','Ana','R'),
            ('Q3','K2','R','Bo'), ('Q4','K1','R','Ana')]
bad = [*baseline[:1], ('Q2','K1','Ana','L'), *baseline[2:]]
fixed = [*bad[:3], ('Q3a','K1','L','R'), bad[3]]

def replay(actions):
    hands = dict(K1='L', K2='R')
    errors = []
    for cue, copy, start, end in actions:
        if hands[copy] != start:
            errors.append((cue, copy, hands[copy], start))
        else:
            hands[copy] = end
    return hands, errors

assert replay(baseline) == ({'K1':'Ana','K2':'Bo'}, [])
assert replay(bad) == ({'K1':'L','K2':'Bo'}, [('Q4','K1','L','R')])
assert replay(fixed) == replay(baseline)
for name, actions in [('baseline', baseline), ('changed',bad), ('runner',fixed)]:
    print(name, replay(actions))
duet = [('Q5','K1','L','Ana'), ('Q5','K1','Ana','R')]
for arrangement in permutations(duet):
    print('same-cue input-order sensitivity', replay(arrangement))
assert replay(duet) != replay(list(reversed(duet)))
