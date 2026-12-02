"""Direct calendar placement on the twelve-course fixture, outside the state search."""
from collections import defaultdict
import json
from pathlib import Path


def enumerate_calendar(data, horizon):
    rows = data['courses']
    calendar = (data['calendar'] * horizon)[:horizon]
    assigned = dict.fromkeys(data['completed'], 0)
    used_credits = [0] * horizon
    used_seats = [0] * horizon
    total = 0
    possible = defaultdict(set)
    domains = {r['id']: [t for t, phase in enumerate(calendar) if phase['name'] in r['offered']]
               for r in rows}

    def visit():
        nonlocal total
        pending = [r for r in rows if r['id'] not in assigned]
        if not pending:
            total += 1
            for r in rows:
                possible[r['id']].add(assigned[r['id']])
            return
        ready = [r for r in pending if all(p in assigned for p in r['requires'])]
        row = min(ready, key=lambda r: (len(domains[r['id']]), r['id']))
        first = max((assigned[p] for p in row['requires']), default=0)
        for slot in domains[row['id']]:
            if slot < first or used_seats[slot] >= calendar[slot]['max_courses']:
                continue
            if used_credits[slot] + row['credits'] > calendar[slot]['credits']:
                continue
            assigned[row['id']] = slot + 1
            used_seats[slot] += 1
            used_credits[slot] += row['credits']
            visit()
            del assigned[row['id']]
            used_seats[slot] -= 1
            used_credits[slot] -= row['credits']
    visit()
    return total, {k: sorted(v) for k, v in possible.items()}


if __name__ == '__main__':
    root = Path(__file__).resolve().parent.parent
    data = json.loads((root/'examples/meteorology.json').read_text())
    result = json.loads((root/'evidence/meteorology-options.json').read_text())
    for horizon in [7,8]:
        count, choices = enumerate_calendar(data, horizon)
        print(f'Horizon {horizon}: {count} full assignments')
        if horizon == 7:
            assert count == 0
        else:
            assert str(count) == result['alternatives']['schedule_count']
            assert choices == result['alternatives']['possible_semesters']
            print(f'Exact possible semesters agree for all {len(choices)} catalog courses.')
