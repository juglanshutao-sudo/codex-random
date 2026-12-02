"""Independent path-list oracle for P12 V3. All production calls use the CLI."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3].parent/'jug-calendar--f9ea--p12'


def run(*args, expected=0):
    cp = subprocess.run([sys.executable, '-B', str(ROOT/'jug.py'), *map(str,args)],
                        text=True, capture_output=True)
    assert cp.returncode == expected, (args, cp.returncode, cp.stdout, cp.stderr)
    return json.loads(cp.stdout) if cp.stdout else cp.stderr.strip()


def enumerate_histories(puzzle):
    names = [j['name'] for j in puzzle['jugs']]
    caps = tuple(j['capacity'] for j in puzzle['jugs'])
    start = tuple(j['start'] for j in puzzle['jugs'])
    def finish(state):
        goal = puzzle['goal']
        if 'any' in goal:
            return goal['any'] in state
        return all(state[names.index(k)] == v for k,v in goal['volumes'].items())
    def nexts(state):
        for i in range(len(names)):
            for op in puzzle['operations']:
                for j in range(len(names)) if op == 'pour' else [i]:
                    child = list(state)
                    if op == 'fill':
                        child[i] = caps[i]
                    elif op == 'empty':
                        child[i] = 0
                    elif i != j:
                        while child[i] and child[j] < caps[j]:
                            child[i] -= 1
                            child[j] += 1
                    if tuple(child) != state:
                        yield tuple(child)
    paths = [(start,)]
    visited = set()
    while paths:
        goals = [path for path in paths if finish(path[-1])]
        if goals:
            return sorted(goals, key=lambda p: p[::-1])
        visited.update(p[-1] for p in paths)
        paths = [(*p,s) for p in paths for s in nexts(p[-1]) if s not in visited]
    return []


def main():
    with TemporaryDirectory() as d:
        work = Path(d)
        spec, proof = work/'puzzle.json', work/'proof.json'
        for title, puzzle in [
            ('four named jugs', json.loads((ROOT/'examples/many-routes.json').read_text())),
            ('several goal states', {'jugs':[{'name':k,'capacity':v,'start':0}
                                             for k,v in zip('ABC',(2,3,4))],
                                     'operations':['fill','empty','pour'],'goal':{'any':1}}),
            ('UVa 571', json.loads((ROOT/'examples/uva571.json').read_text()))]:
            spec.write_text(json.dumps(puzzle))
            histories = enumerate_histories(puzzle)
            for rank, expected in enumerate(histories):
                result = run('solve',spec,'--rank',rank)
                actual = (expected[0], *(tuple(row['after']) for row in result['route']))
                assert actual == expected
                assert result['shortest_routes'] == str(len(histories))
                proof.write_text(json.dumps(result))
                assert run('verify',spec,proof)['route_rank'] == str(rank)
                assert run('replay',spec,proof)['goal_reached'] is True
            print(title, 'length',len(histories[0])-1,'all ranks checked',len(histories),
                  'distinct goal states',len({p[-1] for p in histories}))
            assert 'rank' in run('solve',spec,'--rank',len(histories),expected=2)
            assert 'rank' in run('solve',spec,'--rank','-1',expected=2)
            for bad_rank in ['99','00',True,2]:
                result['route_rank'] = bad_rank
                proof.write_text(json.dumps(result))
                assert 'rank' in run('verify',spec,proof,expected=2)
        # Same optimal endpoint and distance, deliberately attach the previous valid ordinal.
        example = ROOT/'examples/many-routes.json'
        forged = run('solve',example,'--rank',23)
        forged['route_rank'] = '22'
        proof.write_text(json.dumps(forged))
        print('swapped adjacent rank:',run('verify',example,proof,expected=2))
        spec.write_text('{"jugs":[],"jugs":[],"operations":[],"goal":{"any":0}}')
        print('duplicate key:',run('solve',spec,expected=2))
        sample = ROOT/'examples/uva571.json'
        bad = run('solve',sample)
        bad['route'][0]['after'][0] = False
        proof.write_text(json.dumps(bad))
        print('tampered water type, budget 1:',run('verify',sample,proof,'--budget',1,expected=2))
        wrong = run('solve',sample)
        proof.write_text(json.dumps(wrong))
        print('different puzzle:', run('verify',example,proof,expected=2))


if __name__ == '__main__':
    main()
