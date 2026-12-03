"""Acceptance checks, including a separate brute-force simple multigraph cycle oracle."""
from collections import defaultdict
from fractions import Fraction as Q
from itertools import combinations
from pathlib import Path
import subprocess
import sys
import tempfile
from score import compile_score, Conflict, ScoreError, product

ROOT = Path(__file__).resolve().parent
EX = ROOT / 'examples'


def load(name):
    return (EX / name).read_text()


def exhaustive(source):
    # Independent edge expansion for these fixtures, then enumerate all simple cycles
    # (including parallel edges), with rotation/reversal removed by edge IDs.
    adjacency = defaultdict(list)
    n = 0
    def edge(a, b, q):
        nonlocal n
        n += 1
        adjacency[a].append((b, q, n))
        adjacency[b].append((a, 1/q, n))
    for line in source.splitlines():
        w = line.split()
        if not w or w[0].startswith('#'):
            continue
        if w[0] == 'chord':
            notes = [(w[1]+'.'+s[0], Q(s.split('@')[1])) for s in w[3:]]
            for (a, x), (b, y) in combinations(notes, 2):
                edge(a,b,y/x)
        if w[0] == 'anchor':
            edge('Hz', w[1], Q(w[2]))
        if w[0] in ('hold','close'):
            edge(w[1], w[2], Q(w[3]) if len(w) == 4 else Q(1))
    bad = {}
    for start in adjacency:
        def walk(node, visited, used, value):
            for nxt, factor, idx in adjacency[node]:
                if idx in used:
                    continue
                edges = used | {idx}
                q = value * factor
                if nxt == start and q != 1:
                    bad[frozenset(edges)] = len(edges)
                if nxt not in visited and nxt >= start:
                    walk(nxt, visited | {nxt}, edges, q)
        walk(start, {start}, set(), Q(1))
    return sorted(bad.values())


def error(source, msg):
    try:
        compile_score(source)
    except ScoreError as exc:
        assert msg in str(exc), exc
        return
    raise AssertionError('accepted invalid score')


def cli(*args):
    return subprocess.run([sys.executable,'-B',str(ROOT/'choir.py'),*map(str,args)],
                          capture_output=True, text=True)


if __name__ == '__main__':
    drift = compile_score(load('drift.choir'))
    repaired = compile_score(load('repaired.choir'))
    assert drift.hz['end.B']/drift.hz['I.B'] == Q(80,81)
    assert repaired.hz['end.B']/repaired.hz['I.B'] == 1
    assert repaired.hz['ii.T']/repaired.hz['vi.T'] == Q(81,80)
    for sc in (drift, repaired):
        for c in sc.chords.values():
            for a,b in combinations('BTAS',2):
                assert sc.hz[f'{c.name}.{b}']/sc.hz[f'{c.name}.{a}'] == c.ratios[b]/c.ratios[a]
    print('drift = 80/81; release A3 = 81/80; repaired return = 1; all 60 vertical intervals exact')
    for name, lines, expected in [('locked.choir', [3,6,5,8,7,10,9,12,11,13], Q(80,81)),
                                  ('paths.choir', [8,9,11], Q(80,81)),
                                  ('tie.choir', [2,5,7], Q(80,81)),
                                  ('double-edge.choir', [1,3], Q(81,80))]:
        src = load(name)
        try:
            compile_score(src)
        except Conflict as exc:
            assert [e.line for e in exc.cycle] == lines
            assert product(exc.cycle) == expected
            for e,next_e in zip(exc.cycle, exc.cycle[1:]+exc.cycle[:1]):
                assert e.b == next_e.a
            if name != 'locked.choir':
                lens = exhaustive(src)
                assert len(lines) == lens[0]
                if name.startswith('paths'):
                    assert len(set(lens)) > 1 and lens.count(lens[0]) > 1
                print(f'{name}: enumerated {len(lens)} inconsistent cycles; lengths {sorted(set(lens))}; shortest = {len(lines)}')
        else:
            raise AssertionError('missing conflict')
    single = '\n'.join(load('drift.choir').splitlines()[:4])
    assert compile_score(single).hz['I.B'] == 132
    error(single.replace('anchor I.B 132',''), 'line 3')
    error(single+'\nclose I.B nowhere.B', 'line 5')
    error(single.replace('@3/2','@1/0'), 'line 3')
    error(load('drift.choir').replace('T=A3@3/2','T=A4@3/2'), 'line 8')
    error(load('drift.choir').replace('hold vi.T ii.T', 'hold vi.T ii.B'), 'line 8')
    error(single+'\nclose I.B I.B 3/2\nunknown', 'line 5')
    # Two components may have distinct anchors, while an erroneous second anchor fails.
    second = single.splitlines()[2].replace('chord I','chord Z')
    both = compile_score(single+'\n'+second+'\nanchor Z.B 130')
    assert both.hz['Z.B'] == 130 and both.hz['I.B'] == 132
    error(single+'\nanchor I.B 130', 'line 5')
    print('single chord, separate anchors, missing anchor, unknown event, invalid ratio, octave/voice ties, self-loop, source-order stop: OK')
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        revised = path/'revised.choir'
        assert cli('check', EX/'locked.choir').returncode == 2
        assert cli('release', EX/'locked.choir', 8, '-o', revised).returncode == 0
        assert revised.read_bytes() == (EX/'repaired.choir').read_bytes()
        assert cli('release', EX/'locked.choir', 13, '-o', path/'bad').returncode == 1
        assert cli('release', EX/'locked.choir', 8, '-o', revised).returncode == 1
        assert cli('check', revised).returncode == 0
        dest = path/'export'
        assert cli('render', EX/'locked.choir', '-o', dest).returncode == 2 and not dest.exists()
        assert cli('render', revised, '-o', dest).returncode == 0
        assert cli('render', revised, '-o', dest).returncode == 1
        for f in dest.iterdir():
            assert f.read_bytes() == (EX/'repaired'/f.name).read_bytes()
        print('CLI status codes, score save/reopen, conflict no output, overwrite refusal, all seven regenerated files byte-identical: OK')
