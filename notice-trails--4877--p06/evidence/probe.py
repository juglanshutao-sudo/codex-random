"""V0 experiment: resolve both Crossref fields on the pinned production samples."""
import json
from collections import defaultdict
from pathlib import Path

links = defaultdict(list)
root = Path(__file__).resolve().parents[1]
for file in sorted((root / 'examples/snapshots').glob('*.json')):
    work = json.loads(file.read_text())['message']
    for field in ('update-to', 'updated-by'):
        for item in work.get(field, []):
            pair = work['DOI'], item['DOI']
            if field == 'updated-by':
                pair = tuple(reversed(pair))
            links[pair].append((item['type'], item['source'], item['updated']['date-time'][:10]))
for (notice, affected), rows in sorted(links.items()):
    print(notice, '->', affected, len(rows), sorted(set(rows)))
assert len(links) == 3
r = links[('10.1177/17588359231172420', '10.1177/1758835920922055')]
assert len(r) == 4 and {row[1] for row in r} == {'publisher', 'retraction-watch'}
e = links[('10.1016/j.lungcan.2026.109332', '10.1016/j.lungcan.2003.10.006')]
assert {row[2] for row in e} == {'2026-02-13', '2026-05-01'}
