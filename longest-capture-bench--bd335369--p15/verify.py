"""Reproducible differential and CLI checks. Run with python3 -B verify.py."""
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

import oracle
from draughts import Position, adjudicate, enumerate_moves, frames

ROOT = Path(__file__).resolve().parent


def read(name):
    return Position.read(json.loads((ROOT / 'samples' / f'{name}.json').read_text()))


def make(pieces, turn='white'):
    return Position.read({'turn': turn, 'rows': oracle.diagram(pieces)})


def legal_map(position):
    return {m.path: m.victims for m in enumerate_moves(position).legal}


def compare(pos):
    rows = pos.data()['rows']
    want = oracle.legal(rows, pos.turn)
    actual = enumerate_moves(pos)
    assert {m.path: m.victims for m in actual.legal} == want, pos.data()
    count_before = sum(ch not in '.#' for row in rows for ch in row)
    for move in actual.legal:
        replay = frames(pos, move)
        end = replay['after']
        count_after = sum(ch not in '.#' for row in end['rows'] for ch in row)
        assert count_before - count_after == len(move.victims)
        for i, frame in enumerate(replay['frames'], 1):
            for number in move.victims[:i]:
                r, c = oracle.SQUARES[number-1]
                assert frame['rows'][r][c] == rows[r][c]
                assert end['rows'][r][c] == '.'
        assert Position.read(end).turn != pos.turn
    return len(actual.legal)


def cli(*args, code=0):
    process = subprocess.run([sys.executable, '-B', str(ROOT/'bench.py'), *map(str,args), '--json'],
                             cwd=ROOT, text=True, capture_output=True, check=False)
    assert process.returncode == code, (args, process.stdout, process.stderr)
    return json.loads(process.stdout)


def checkpoints():
    short = read('short')
    refused = adjudicate(short, (32, 21))
    assert refused['reason'] == 'short_capture' and refused['captured'] == 1
    assert refused['witness'] == {'path':[32,23,12], 'victims':[28,18]}
    assert adjudicate(short, (32,23))['reason'] == 'must_continue'
    assert legal_map(read('tied')) == {(32,21):(27,), (32,23):(28,)}
    assert len(legal_map(read('blocker'))) == 6
    assert adjudicate(read('blocker'),(28,17,39))['reason'] == 'illegal_hop'
    transit = adjudicate(read('transit'),(13,2,11))
    assert not transit['promoted'] and Position.read(transit['after']).cells[11] == 'w'
    crown = adjudicate(make({13:'w',8:'B'}),(13,2))
    assert crown['promoted'] and Position.read(crown['after']).cells[2] == 'W'
    backward = adjudicate(make({22:'w',27:'b'}),(22,31))
    assert backward['status'] == 'accepted'
    across = make({32:'w',28:'b',18:'b',35:'w',30:'b'})
    assert adjudicate(across,(35,24))['reason'] == 'short_capture'
    assert adjudicate(across,(32,27))['reason'] == 'capture_required'
    loop = make({28:'W',23:'b',13:'b',12:'b',22:'b'})
    assert legal_map(loop)[(28,19,8,17,28)] == (23,13,12,22)
    assert len(legal_map(read('initial'))) == 9
    assert not legal_map(make({1:'B',6:'w'}))  # white at 6 blocked by B on 1
    assert not legal_map(make({6:'w'}))        # other side has no pieces
    assert not legal_map(make({6:'w'}, 'black'))
    print('Fixed cases: short/long, compulsory, equal counts, cross-piece maximum, '
          'blocker, both promotions, backward jump, origin revisit, opening and terminal: passed')


def corpus():
    # Exhaust every allocation and piece type for a 3-piece position on this patch.
    patch = (12, 13, 17, 18, 22, 23, 27, 28)
    count = paths = 0
    for start in patch:
        for b, c in itertools.combinations((x for x in patch if x != start), 2):
            for p, q, r in itertools.product(('w','W'), ('b','B'), ('b','B')):
                for side in ('white', 'black'):
                    paths += compare(make({start:p, b:q, c:r}, side))
                    count += 1
    print(f'Exhaustive patch: {count} positions, {paths} full legal routes matched and replayed')
    randomizer = random.Random(20261202)
    count = paths = 0
    for _ in range(600):
        squares = randomizer.sample(range(1,51), randomizer.randint(2,10))
        pieces = {}
        for n, square in enumerate(squares):
            side = ['w','b'][n % 2]
            must_crown = (side == 'w' and square <= 5) or (side == 'b' and square >= 46)
            pieces[square] = side.upper() if must_crown or randomizer.randrange(2) else side
        paths += compare(make(pieces, randomizer.choice(['white','black'])))
        count += 1
    print(f'Seeded full-board: {count} positions, {paths} full legal routes matched and replayed')


def commands():
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        target = folder/'turn.json'
        assert cli('judge','samples/short.json',32,21,'--save',target,code=1)['reason']=='short_capture'
        assert not target.exists()
        accepted = cli('judge','samples/short.json',32,23,12,'--save',target)
        assert cli('replay',target)['after'] == accepted['after']
        original = target.read_bytes()
        cli('judge','samples/short.json',32,23,12,'--save',target,code=2)
        assert target.read_bytes() == original
        new = folder/'later.json'
        next_path = cli('list',target)['moves'][0]['path']
        cli('judge',target,*next_path,'--save',new)
        assert cli('replay',new)['plies'] == 2
        broken = json.loads(new.read_text())
        broken['moves'][-1] = [2,50]
        new.write_text(json.dumps(broken))
        assert 'ply 2' in cli('replay',new,'--ply',1,code=2)['message']
        budget = cli('list','samples/short.json','--limit',1,code=3)
        assert budget['status'] == 'incomplete' and 'moves' not in budget
        assert cli('list','samples/short.json','--limit',4)['nodes'] == 4
        assert cli('judge','samples/short.json',32,23,12,'--limit',3,code=3)['status']=='incomplete'
        assert cli('judge','samples/short.json',51,12,code=2)['status']=='error'
        assert cli('replay','samples/initial.json',code=2)['status']=='error'
        bad = folder/'bad.json'
        bad.write_text('{"turn":"white","turn":"black","rows":[]}')
        assert 'duplicate' in cli('list',bad,code=2)['message']
        bad.write_text(json.dumps({'turn':'white','rows':['..........']*10}))
        assert 'light square' in cli('list',bad,code=2)['message']
    record = cli('replay','samples/jansen-wesselink.json','--ply',16)
    assert record['plies'] == 18 and record['turns'][0]['turn']['move'] == {
        'path':[19,28,37], 'victims':[23,32]}
    print('CLI: accepted/rejected, exclusive save, append, replay, corrupt later ply, '
          'invalid input, budget cutoff/exact threshold, FMJD published 18 plies: passed')


if __name__ == '__main__':
    checkpoints()
    corpus()
    commands()
