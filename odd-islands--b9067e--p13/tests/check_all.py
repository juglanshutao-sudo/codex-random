"""Run from project root: python3 -B tests/check_all.py"""
import copy
from functools import lru_cache
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from checker import verify
from graphio import InputError, parse_graph, read_json
from matching import solve


def optimum(n, edges):
    nbr = [0] * n
    for a, b in edges:
        nbr[a] |= 1 << b
        nbr[b] |= 1 << a

    @lru_cache(None)
    def search(mask):
        if not mask:
            return 0
        bit = mask & -mask
        rem = mask ^ bit
        choices = rem & nbr[bit.bit_length() - 1]
        score = search(rem)
        while choices:
            w = choices & -choices
            score = max(score, 1 + search(rem ^ w))
            choices ^= w
        return score

    return search((1 << n) - 1)


def exhaustive():
    total = 0
    for n in range(7):
        possible = list(combinations(range(n), 2))
        labels = list(map(str, range(n)))
        for mask in range(1 << len(possible)):
            edges = [edge for i, edge in enumerate(possible) if mask & (1 << i)]
            graph = {v: set() for v in labels}
            for a, b in edges:
                graph[str(a)].add(str(b))
                graph[str(b)].add(str(a))
            proof = verify(graph, solve(graph))
            assert proof["pairs"] == optimum(n, edges), (n, mask)
            total += 1
        print(f'n={n}, graphs={1 << len(possible)}')
    print('matching-size and certificate checks:', total)


def rejected(fn, *args):
    try:
        fn(*args)
    except InputError as err:
        print('rejected:', err)
        return
    raise AssertionError('accepted invalid input')


def regressions():
    for label, expected in [('club', 5), ('florence', 7), ('nested', 3)]:
        graph = parse_graph(read_json(ROOT / f'examples/{label}.json'))
        events = []
        cert = solve(graph, events)
        assert verify(graph, cert)['pairs'] == expected
        if label == 'nested':
            assert not cert['unmatched']
            assert any(ev['nested'] for ev in events)
            print('nested contractions:', json.dumps(events))
        if label == 'club':
            assert cert['barrier'] == ['小林']
            for key, new in [('barrier', []), ('matching', cert['matching'] * 2),
                             ('matching', [['小林', '外来者']]), ('components', []),
                             ('unmatched', []), ('format', 'odd-islands/0')]:
                rejected(verify, graph, {**cert, key: new})
            forged = copy.deepcopy(cert)
            forged['components'][0]['parity'] = 'even'
            rejected(verify, graph, forged)
            # This certificate's claims agree internally but fail the upper bound.
            star = parse_graph({'vertices': ['C','A','B','D'], 'edges': [['C',v] for v in 'ABD']})
            weak = solve(star)
            weak.update(barrier=[], components=[{'vertices': list(star), 'parity': 'even'}])
            rejected(verify, star, weak)
    for edges in [[['a','a']], [['a','b'],['b','a']], [['a','?']], ['ab']]:
        rejected(parse_graph, dict(vertices=['a','b'], edges=edges))
    rejected(parse_graph, dict(vertices=['a','a'], edges=[]))
    with tempfile.TemporaryDirectory() as tmp:
        bad = Path(tmp) / 'bad.json'
        bad.write_text('{"vertices": [], "edges": [], "edges": []}')
        cmd = [sys.executable, '-B', str(ROOT/'odd_islands.py'), 'solve', str(bad)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 2 and '重复' in result.stderr and not result.stdout
        print('CLI duplicate key:', result.stderr.strip())


if __name__ == '__main__':
    regressions()
    exhaustive()
