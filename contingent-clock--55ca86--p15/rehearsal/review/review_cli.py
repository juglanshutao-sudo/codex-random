"""Run on project bytes exported from the named commit. No author code imports."""
import argparse
import copy
import hashlib
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys

from truth import BEAT_WINDOWS, results


PROJECT = 'contingent-clock--55ca86--p15'
FREEZE = '59fa455e15cac20d2e01041059e309361ba7e36d'


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + '\n'


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def export(repo, commit, dest):
    git(repo, 'merge-base', '--is-ancestor', FREEZE, commit)
    assert git(repo, 'rev-parse', commit).decode().strip() == commit
    tree = git(repo, 'rev-parse', commit + ':' + PROJECT).decode().strip()
    manifest = git(repo, 'ls-tree', '-rz', tree).split(b'\x00')
    for entry in filter(None, manifest):
        meta, filename = entry.split(b'\t', 1)
        mode, kind, sha = meta.decode().split()
        rel = Path(os.fsdecode(filename))
        assert kind == 'blob' and mode in ('100644', '100755') and '..' not in rel.parts
        content = git(repo, 'cat-file', 'blob', sha)
        assert hashlib.sha1(b'blob ' + str(len(content)).encode() + b'\x00' + content).hexdigest() == sha
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(content)
        out.chmod(0o555 if mode == '100755' else 0o444)
    return tree, len(manifest) - 1


class Runner:
    def __init__(self, source, out):
        self.source, self.out = source, out
        self.log = []

    def run(self, tag, args, rc=0):
        argv = [sys.executable, '-B', str(self.source / 'clock.py'), *map(str, args)]
        proc = subprocess.run(argv, cwd=self.source, capture_output=True, text=True, timeout=30)
        self.log.append(dict(tag=tag, argv=argv, code=proc.returncode, stdout=proc.stdout, stderr=proc.stderr))
        self.write_log()
        assert proc.returncode == rc, (tag, proc.returncode, proc.stdout[-500:], proc.stderr[-500:])
        return proc.stdout

    def write_log(self):
        (self.out / 'calls.json').write_text(json_text(self.log))

    def write(self, name, x):
        path = self.out / name
        path.write_text(json_text(x))
        return path


def main(commit, repo, output):
    root = Path(output)
    root.mkdir(parents=True, exist_ok=False)
    source = root / 'source'
    tree, count = export(repo, commit, source)
    run = Runner(source, root)
    summary = {'commit': commit, 'tree': tree, 'exported_blobs': count,
               'python': sys.version.split()[0], 'checks': {}, 'replays': {}}
    chk = summary['checks']

    def clock(tag, args, rc=0):
        return run.run(tag, args, rc)

    def query(tag, args, expectation):
        result = json.loads(clock(tag, args))
        assert result['status'] == expectation, (tag, expectation, result)
        chk[tag] = result['status']
        return result

    def reject(tag, args):
        clock(tag, args, 2)
        err = run.log[-1]['stderr'].strip()
        assert err and 'Traceback' not in err, (tag, err)
        chk[tag] = err

    data, names, policy, graph = {}, {}, {}, {}
    for name in BEAT_WINDOWS:
        truth = results(name)
        net = names[name] = source / 'rehearsal' / (name + '.json')
        art = policy[name] = root / (name + '.result.json')
        assert net.read_bytes() == git(repo, 'cat-file', 'blob', FREEZE + ':' + PROJECT + '/rehearsal/' + name + '.json')
        clock(name + ' synthesize', ['check', net, '--out', art])
        result = data[name] = json.loads(art.read_text())
        verdict = 'CONTROLLABLE' if truth['now_strategies_on_reachable_histories'] else 'UNCONTROLLABLE'
        assert result['status'] == verdict
        counts = sorted([row['durations']['Proof'], row['durations']['Go'], row['feasible_schedules']] for row in result['scenarios'])
        assert counts == truth['counts'], (name, counts, truth['counts'])
        assert result['every_scenario_feasible'] == all(n for _, _, n in counts)
        chk[name + ' synthesize'] = dict(status=verdict, counts=counts)
        if verdict == 'UNCONTROLLABLE':
            query(name + ' reopen certificate', ['verify-counter', net, art], 'VERIFIED')
            continue
        compact = graph[name] = root / (name + '.graph.json')
        clock(name + ' save graph', ['compact', net, art, '--out', compact])
        expected_worlds = set(itertools.product((1, 2), (2, 3)))

        def audit(result):
            assert result['verified'] == 4
            runs = {}
            for world in result['runs']:
                times = world['times']
                proof, go = world['durations']['Proof'], world['durations']['Go']
                beat = go + 1 if name == 'post' else 1
                assert times == {'Z': 0, 'Proof': proof, 'Go': go, 'Cut': go, 'Beat': beat}
                assert len(world['trace']) == 5
                for tick, row in enumerate(world['trace']):
                    signals = {s for s in ['Proof', 'Go'] if times[s] == tick}
                    actions = {s for s in ['Cut', 'Beat'] if times[s] == tick}
                    assert row['tick'] == tick and set(row['observe']) == signals and set(row['act']) == actions, row
                runs[proof, go] = world['trace']
            assert set(runs) == expected_worlds
            return runs
        reports = []
        for typ, path in [('tree', art), ('graph', compact)]:
            rep = query(name + ' reopen ' + typ, ['replay', net, path, '--all', '--replay-budget', '20'], 'VERIFIED')
            reports.append(audit(rep))
        assert reports[0] == reports[1]
        summary['replays'][name] = 4
        for (p, g), trace in reports[1].items():
            orders = [False, True] if p == g else [False]
            for reverse in orders:
                label = f'{name} dispatch {p},{g} reverse={reverse}'
                obs = [dict(tick=t['tick'], observe=sorted(t['observe'], reverse=reverse)) for t in trace]
                inp = root / (label + '.jsonl')
                inp.write_text(''.join(json.dumps(x) + '\n' for x in obs))
                lines = [json.loads(s) for s in clock(label, ['dispatch', net, compact, '--observations', inp]).splitlines()]
                assert len(lines) == 6 and lines[-1]['finished']['Cut'] == g
                for x, y in zip(trace, lines):
                    assert y['tick'] == x['tick'] and set(y['act']) == set(x['act']), (label, y)
                chk[label] = lines[-1]

    net, art, compact = names['post'], policy['post'], graph['post']
    query('schedule-low', ['check', net, '--schedule-budget', '99'], 'UNKNOWN')
    query('schedule-exact', ['check', net, '--schedule-budget', '100'], 'CONTROLLABLE')
    game = data['post']['game_work_units']
    query('game-low', ['check', net, '--game-budget', game-1], 'UNKNOWN')
    query('game-exact', ['check', net, '--game-budget', game], 'CONTROLLABLE')
    partial = query('replay-low', ['replay', net, compact, '--all', '--replay-budget', '19'], 'UNKNOWN')
    assert not partial.get('verified') and not partial.get('runs')
    cert = policy['exact-lead']
    for tag in ('exact-lead', 'late-proof'):
        query(tag + ' counter budget', ['verify-counter', names[tag], policy[tag], '--verify-budget', '1'], 'UNKNOWN')
    reject('cross-network-graph', ['replay', names['wide-lead'], compact, '--all'])
    reject('cross-network-certificate', ['verify-counter', names['late-proof'], cert])

    damaged = copy.deepcopy(data['exact-lead'])
    damaged['counterstrategy']['every_action_loses'].pop()
    f = run.write('negative.missing-action.json', damaged)
    reject('incomplete-refutation', ['verify-counter', names['exact-lead'], f])

    damaged = copy.deepcopy(data['exact-lead'])
    def forge(node, previous):
        tick = node['tick']
        for entry in node['every_action_loses']:
            path = previous + [(tick, set(node['observe']), set(entry['action']))]
            if 'then' in entry:
                if forge(entry['then'], path):
                    return True
            elif 'no_completion_in' in entry:
                for p, g in itertools.product((1, 2), (2, 3)):
                    table = {'Proof': p, 'Go': g, 'Cut': g, 'Beat': g-1}
                    def agree(step):
                        t, seen, chosen = step
                        return (set(k for k in ('Proof', 'Go') if table[k] == t) == seen and
                                set(k for k in ('Beat', 'Cut') if table[k] == t) == chosen)
                    if all(map(agree, path)):
                        entry['no_completion_in'] = {'Proof': p, 'Go': g}
                        return True
        return False
    assert forge(damaged['counterstrategy'], [])
    f = run.write('negative.feasible-witness.json', damaged)
    reject('feasible-world-as-refutation', ['verify-counter', names['exact-lead'], f])

    damaged = json.loads(compact.read_text())
    nodes = damaged['policy_graph']['nodes']
    branch = next(branch for node in nodes for branch in node.get('branches', []) if set(branch['observe']) == {'Proof', 'Go'})
    assert 'Cut' in branch['act']
    branch['act'].remove('Cut')
    f = run.write('positive.missing-cut.json', damaged)
    reject('missing-Cut-on-joint-observation', ['replay', net, f, '--all'])

    damaged = json.loads(compact.read_text())
    node = next(n for n in damaged['policy_graph']['nodes'] if any(set(b['observe']) == {'Proof', 'Go'} for b in n.get('branches', [])))
    node['branches'] = [b for b in node['branches'] if set(b['observe']) != {'Proof','Go'}]
    f = run.write('positive.missing-dual-observation.json', damaged)
    reject('missing-joint-observation', ['replay', net, f, '--all'])
    miss = root / 'invalid-stream.jsonl'
    miss.write_text(''.join(json.dumps({'tick': t, 'observe': ['Go'] if t == 2 else []}) + '\n' for t in range(5)))
    reject('missing-mandatory-Proof', ['dispatch', net, compact, '--observations', miss])
    assert not any('Cut' in json.loads(line).get('act', []) for line in run.log[-1]['stdout'].splitlines())
    summary['calls'] = len(run.log)
    run.write('summary.json', summary)
    print(json_text(summary))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('commit')
    p.add_argument('--repo', required=True, help='a Git checkout containing the reviewed commit')
    p.add_argument('--output', required=True)
    a = p.parse_args()
    main(a.commit, a.repo, a.output)
