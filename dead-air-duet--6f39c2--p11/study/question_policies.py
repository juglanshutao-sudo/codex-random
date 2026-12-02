"""Exact random-choice probabilities under explicit paper question-selection rules."""
from functools import cache
from fractions import Fraction
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from duet import BASE, QUESTIONS, WORLDS, initial, load_case

# A bit represents a complete candidate sequence, not a possible reply.
MASKS = [sum(1<<i for i,w in enumerate(WORLDS) if w.index(q[0]) < w.index(q[1])) for q in QUESTIONS]


def probability(case, policy):
    roles = initial(case)
    root = [sum(1<<WORLDS.index(w) for w in ws) for ws in roles]
    all_codes = tuple(range(len(QUESTIONS)))
    focus = [tuple(QUESTIONS.index(q) for q in r['focus']) for r in case['roles']]

    @cache
    def chance(west,east,who,left):
        if west.bit_count() == east.bit_count() == 1:
            return Fraction(1)
        if not left:
            return Fraction(0)
        ask, respond = (west,east) if who == 0 else (east,west)
        options = focus[who] if policy == 'paper_dial' else all_codes
        split = {i:min((ask & MASKS[i]).bit_count(), (ask & ~MASKS[i]).bit_count()) for i in options}
        if policy in ('open_only','paper_dial'):
            options = [i for i in options if split[i]] or options
        elif policy == 'most_balanced':
            options = [i for i in options if split[i] == max(split.values())]
        total = Fraction(0)
        for i in options:
            yes = respond & MASKS[i]
            possible = ask
            if yes == respond:
                possible = ask & MASKS[i]
            elif yes == 0:
                possible = ask & ~MASKS[i]
            pair = (possible,respond) if who == 0 else (respond,possible)
            total += chance(*pair,1-who,left-1)
        return total / len(options)

    value = chance(*root,0,case['budget'])
    return {'fraction':str(value),'percent':round(float(100*value),5),'memo_states':chance.cache_info().currsize}


if __name__ == '__main__':
    report = {}
    policies = ('unrestricted','open_only','most_balanced','paper_dial')
    for path in sorted((BASE/'cases').glob('*.json')):
        case = load_case(path)
        report[case['id']] = {policy:probability(case,policy) for policy in policies}
    print(json.dumps(report,indent=2))
