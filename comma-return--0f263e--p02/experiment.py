"""Deterministic registered corpus and paired comparisons."""
import csv
import json
from itertools import combinations
from pathlib import Path
from tuning import Chord, measure, parse_score, solve

BUDGETS = (0, 2, 4, 8, 12, 16, 24)
BRIDGES = {'A': ['C', 'Am', 'Dm', 'G'], 'B': ['C', 'F', 'Dm', 'G'], 'C': ['C', 'Em', 'G']}


def bridge(letter, stage):
    return [Chord((c.root+7*stage) % 12, c.minor)
            for c in parse_score(BRIDGES[letter]+['C'])[:-1]]


def corpus():
    for out, back in combinations(BRIDGES, 2):
        for depth in (1, 2, 3):
            chords = [Chord(0, False)]
            for stage in range(depth):
                chords.extend(bridge(out, stage)[1:])
            for stage in reversed(range(depth)):
                chords.extend(bridge(back, stage)[-2::-1])
            yield f'{out}{back}-{depth}', chords


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n',
                    encoding='utf-8')


def study(output):
    output = Path(output)
    output.mkdir(exist_ok=True, parents=True)
    rows, scores, primary = [], {}, []
    for name, chords in corpus():
        scores[name] = [c.name for c in chords]
        equal = measure(chords, [[0., 0., 0.]]*len(chords))
        released = measure(chords, [c.ideal for c in chords])
        for budget in BUDGETS:
            solutions = {mode: solve(chords, budget, mode) for mode in ('fixed', 'adaptive')}
            fixed, adaptive = [solutions[m]['metrics']['worst_cents'] for m in ('fixed', 'adaptive')]
            relative = 0. if fixed < 1e-7 else 1-adaptive/fixed
            row = dict(loop=name, budget=budget, chords=len(chords), equal_worst=equal['worst_cents'],
                       released_worst=released['worst_cents'], released_jump=released['max_common_jump_cents'],
                       fixed_worst=fixed, adaptive_worst=adaptive, relative_drop=relative)
            for mode, solution in solutions.items():
                row.update({mode+'_'+k: v for k, v in solution['metrics'].items() if k!='worst_cents'})
                row[mode+'_lower'] = solution['lower_bound_cents']
            rows.append(row)
            if budget == 8:
                primary.append(dict(loop=name, fixed=fixed, adaptive=adaptive,
                                    relative_drop=relative, meets_threshold=relative>=0.2-1e-7))
                if name == 'AC-2':
                    dump(output/'example.json', dict(loop=name, chords=scores[name], **solutions))
    with (output/'frontier.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    dump(output/'scores.json', scores)
    hits = sum(p['meets_threshold'] for p in primary)
    report = dict(primary_budget_cents=8, required_loops=5, threshold_relative_drop=0.2,
                  n_loops=len(primary), passing_loops=hits, hypothesis_met=hits>=5, primary=primary)
    dump(output/'primary.json', report)
    return report
