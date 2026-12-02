"""Check the two independent implementations, counterexamples and published run."""
import csv
import io
import json
from collections import Counter
from itertools import combinations_with_replacement
from math import gcd
from pathlib import Path

import oracle
import seat


def main():
    count = 0
    for k in (2, 3, 4):
        for total in range(k, 13):
            ref = {p for p in combinations_with_replacement(range(1, total + 1), k) if sum(p) == total}
            assert set(seat.populations(total, k)) == ref
            for p in sorted(ref):
                if gcd(*p) != 1:
                    continue
                paths = {m: list(seat.divisor_path(p, 8, m)) for m in ('webster', 'jefferson')}
                for h in range(9):
                    assert set(seat.hamilton(p, h)) == oracle.hamilton_oracle(p, h), (p, h)
                    for m, path in paths.items():
                        assert path[h] == oracle.divisor_oracle(p, h, m), (p, h, m)
                    count += 1
    print(f'Hamilton full solution sets and both divisor paths agreed in {count} population/house cases.')
    print('Independent population generation agreed for group counts 2..4 and totals <=12.')
    p = (2**54, 2**54 + 1)
    assert seat.hamilton(p, 1) == ((0, 1),)
    assert list(seat.divisor_path(p, 1, 'webster'))[-1] == (0, 1)
    tie = seat.certificate((1, 1, 1), 1)
    assert {bool(t['losers_zero_based']) for t in tie['transitions']} == {False, True}
    assert seat.hamilton((1, 3, 3), 4) == ((0, 2, 2),)
    assert seat.hamilton((53, 33, 14), 10) == ((5, 3, 2),)
    assert seat.hamilton((53, 33, 14), 11) == ((6, 4, 1),)
    print('Beyond-float precision, cutoff ambiguity, equal winners, and published example passed.')
    counts = io.StringIO()
    small = seat.study([3], 8, 2, 5, counts)
    tally = Counter()
    for row in csv.DictReader(io.StringIO(counts.getvalue())):
        for key in seat.FIELDS:
            tally[row['band'], key] += int(row[key])
    for band, data in small['bands'].items():
        for key in seat.FIELDS:
            assert tally[band, key] == data[key]
    print('CSV row export summed to small-grid JSON totals.')
    published = json.loads((Path(__file__).parent / 'evidence/study.json').read_text())
    actual = json.loads(json.dumps(seat.study([3, 4], 32, 1, 30)))
    assert actual == published
    for b in actual['bands'].values():
        assert b['pairs'] == b['eligible'] + b['excluded']
        assert b['jefferson_losses'] == b['webster_losses'] == 0
        assert b['hamilton_losses'] <= b['certain_losses_all'] <= b['fixed_index_losses_all'] <= b['possible_losses_all']
    print('Full preregistered grid regenerated; every saved JSON field matched.')


if __name__ == '__main__':
    main()
