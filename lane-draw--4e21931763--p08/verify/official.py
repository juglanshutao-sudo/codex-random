import csv
import sys
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from seeding import assign, centiseconds, draw


def read(name):
    with (ROOT/'data'/name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def compare():
    entries = [dict(a, cs=centiseconds(a['time'])) for a in read('singapore.csv')]
    observed = read('official.csv')
    slots = assign(entries, 10, 100, draw(entries, '2025-check', {}))
    by_time, official = defaultdict(set), defaultdict(set)
    people = {(a['name'], a['club']):a for a in entries}
    assert set(people) == {(a['name'], a['club']) for a in observed}
    for row in observed:
        a = people[row['name'],row['club']]
        assert a['cs'] == centiseconds(row['time'])
        if a['cs'] is None:
            group = 'NT'
        else:
            group = a['time']
        by_time[group].add((slots[a['id']]['heat'],slots[a['id']]['lane']))
        official[group].add((int(row['heat']),int(row['lane'])))
    assert by_time == official
    single = sum(len(v)==1 for v in by_time.values())
    ties = {k:len(v) for k,v in by_time.items() if len(v)>1}
    print(f'Official crosscheck: {len(entries)} entrants, 9 heats, {single} individual exact lanes. Tied/NT sets: {ties}.')


if __name__ == '__main__':
    compare()
