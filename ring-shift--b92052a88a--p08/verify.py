"""Offline end-to-end checks, including independent arithmetic from the raw width table."""
import csv
import json
import math
import subprocess
import sys
import tempfile
from collections import defaultdict
from statistics import median
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(script, *args, success=True):
    p = subprocess.run([sys.executable, ROOT/script, *map(str,args)], capture_output=True, text=True)
    assert (p.returncode == 0) == success, (p.returncode,p.stdout,p.stderr)
    return p.stdout


def read_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def audit(source, dest, mapping=None):
    widths = defaultdict(dict)
    for r in read_csv(source):
        widths[r['core']][int(r['year'])] = float(r['width'])
    deltas = {k:{y:math.log(v/series[y-1]) for y,v in series.items()
                 if v>0 and series.get(y-1,0)>0} for k,series in widths.items()}
    mapping = mapping or {k:k for k in widths}
    lookup = {}
    # Reconstruct each peer vote from original observations, not exported medians.
    for r in read_csv(dest/'reference.csv'):
        k,y = r['core'], int(r['reference_year'])
        ids = sorted(j for j in deltas if mapping[j]!=mapping[k] and y in deltas[j])
        trees = sorted({mapping[j] for j in ids})
        assert trees == json.loads(r['peer_trees']) and len(trees) == int(r['peer_count'])
        assert mapping[k] == r['target_tree'] and ids == json.loads(r['peer_ids'])
        if len(trees)<2:
            assert r['median_diff']==''
            continue
        votes = []
        for tree in trees:
            seen = []
            differences = []
            for j in ids:
                if mapping[j] == tree and widths[j] not in seen:
                    seen.append(widths[j])
                    differences.append(deltas[j][y])
            votes.append(median(differences))
        ref = median(votes)
        assert abs(ref-float(r['median_diff'])) < 1e-12
        lookup[k,y] = ref
    windows = json.loads((dest/'windows.json').read_text())
    for w in windows:
        k = w['core']
        yy = [y for y in range(w['start'],w['end']+1)
              if y in deltas[k] and all((k,y+s) in lookup for s in range(-2,3))]
        assert yy == w['years'] and len(yy) == w['pairs']
        for shift, score in w['scores'].items():
            x = [deltas[k][y] for y in yy]
            z = [lookup[k,y+int(shift)] for y in yy]
            a, b = sum(x)/len(x), sum(z)/len(z)
            expected = sum((u-a)*(v-b) for u,v in zip(x,z)) / math.sqrt(
                sum((u-a)**2 for u in x) * sum((v-b)**2 for v in z))
            assert abs(expected-score)<1e-12
    return windows


def fixture(tmp, name, rows):
    path = tmp/(name+'.csv')
    with path.open('w',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['core','year','width'])
        writer.writerows(rows)
    dst = tmp/name
    run('ring_shift.py', path, '--out', dst, '--window', 18, '--step', 6, '--min-pairs', 6)
    return json.loads((dst/'windows.json').read_text())


def write_map(path, mapping):
    with path.open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(('core', 'tree'))
        writer.writerows(mapping.items())


def tree_checks(tmp):
    run('stages/radii.py', tmp)
    source, map_path = tmp/'radii.csv', tmp/'trees.csv'
    mapping = {r['core']:r['tree'] for r in read_csv(map_path)}
    run('ring_shift.py', source, '--out', tmp/'unmapped')
    run('ring_shift.py', source, '--tree-map', map_path, '--out', tmp/'mapped')
    grouped = audit(source, tmp/'mapped', mapping)
    base = json.loads((tmp/'injected/windows.json').read_text())
    assert [w for w in grouped if not w['core'].startswith('same-tree-')] == base
    frozen = json.loads((ROOT/'stages/v2-results.json').read_text())
    for label, folder in [('v1','unmapped'),('v2','mapped')]:
        windows = json.loads((tmp/folder/'windows.json').read_text())
        rows = [r for r in windows if r['core']=='CORT-S-190' and r['start']>=1925]
        assert [{k:r[k] for k in frozen[label][0]} for r in rows] == frozen[label]

    # Independent profile within the duplicated tree: seven aliases still carry one vote.
    mapping['CORT-S-200'] = 'CORT-S-190'
    write_map(tmp/'mixed.csv', mapping)
    run('ring_shift.py',source,'--tree-map',tmp/'mixed.csv','--out',tmp/'mixed')
    audit(source, tmp/'mixed', mapping)
    write_map(tmp/'two.csv', {k:('A' if v=='CORT-S-190' else 'B') for k,v in mapping.items()})
    run('ring_shift.py',source,'--tree-map',tmp/'two.csv','--out',tmp/'two')
    assert all(r['median_diff']=='' and int(r['peer_count'])<=1 for r in read_csv(tmp/'two/reference.csv'))
    assert set(json.loads((tmp/'two/run.json').read_text())['statuses']) == {'insufficient_overlap'}
    for bad in [dict(list(mapping.items())[1:]),dict(mapping, unknown='A')]:
        write_map(tmp/'invalid-map.csv',bad)
        run('ring_shift.py',source,'--tree-map',tmp/'invalid-map.csv','--out',tmp/'bad-map',success=False)
        assert not (tmp/'bad-map').exists()


def influence_checks(tmp):
    trials = read_csv(tmp/'injected/tree_influence.csv')
    assert len(trials)==20 and sum(t['outcome']=='changed' for t in trials)==1
    # Physically remove each omitted tree in a new input and run the main entry again.
    rows = read_csv(tmp/'injected.csv')
    for i,tree in enumerate(sorted({t['omitted_tree'] for t in trials})):
        path = tmp/f'omission-{i}.csv'
        with path.open('w',newline='') as out:
            writer = csv.DictWriter(out,fieldnames=['core','year','width'])
            writer.writeheader()
            writer.writerows(r for r in rows if r['core']!=tree)
        dst = tmp/f'omission-{i}'
        run('ring_shift.py',path,'--out',dst)
        windows = {(r['core'],r['start']):r for r in json.loads((dst/'windows.json').read_text())}
        for trial in (t for t in trials if t['omitted_tree']==tree):
            w = windows[trial['core'],int(trial['start'])]
            assert trial['trial_status']==w['status'] and w['pairs']==int(trial['required_pairs'])
            assert abs(float(trial['r_at_shift'])-w['scores'][trial['shift']])<1e-12
            assert abs(float(trial['gain'])-w['gain'])<1e-12
    run('ring_shift.py',tmp/'injected.csv','--min-peers',5,'--out',tmp/'loss')
    loss = read_csv(tmp/'loss/tree_influence.csv')
    assert loss and all(t['outcome']=='coverage_loss' and int(t['common_pairs'])<int(t['required_pairs']) for t in loss)
    expected = json.loads((ROOT/'stages/v2-results.json').read_text())['injected_conflicts']
    assert read_csv(tmp/'injected/conflicts.csv') == expected
    assert all(j['conflict_ids']=='C1' for j in read_csv(tmp/'injected/remeasure.csv'))


def verify(tmp):
    run('data/prepare.py', tmp)
    count = 0
    for name in ('measured','injected'):
        source,dest = tmp/(name+'.csv'), tmp/name
        assert source.read_bytes() == (ROOT/'data'/source.name).read_bytes()
        run('ring_shift.py', source, '--out', dest)
        for p in (ROOT/'demo'/name).iterdir():
            assert p.read_bytes() == (dest/p.name).read_bytes(), p
        windows = audit(source,dest)
        count += len(windows)
        jobs = read_csv(dest/'remeasure.csv')
        if name == 'measured':
            assert jobs == []
        else:
            assert [(j['core'],j['start'],j['end'],j['shift']) for j in jobs] == [
                ('CORT-S-190','1915','1944','-2'),('CORT-S-190','1925','1974','1')]
    assert json.loads(run('stages/probe.py')) == json.loads((ROOT/'stages/probe-results.json').read_text())
    flat = fixture(tmp, 'flat', [(k,y,1) for k in 'ABC' for y in range(30)])
    assert all(w['status']=='flat_signal' for w in flat)
    tie = fixture(tmp,'ties', [(k,y,1+y%2) for k in 'ABC' for y in range(30)])
    assert all(w['status']=='tied' and w['best_shifts']==[-2,0,2] for w in tie)
    alone = fixture(tmp,'alone', [('A',y,y+1) for y in range(30)])
    assert all(w['status']=='insufficient_overlap' and w['pairs']==0 for w in alone)
    rows = [(k,y,0 if y==8 else 4+y%3) for k in 'ABC' for y in range(30) if y!=15]
    gapped = fixture(tmp, 'gapped', rows)
    assert all(set(w['years']).isdisjoint({8,9,15,16}) for w in gapped)
    # Same measured widths; a whole core labelled one year too late needs a −1 shift.
    inv = [(r['core'],int(r['year'])+int(r['core']=='CORT-S-190'),r['width'])
           for r in read_csv(tmp/'measured.csv')]
    inv_windows = fixture(tmp,'negative',inv)
    assert any(w['core']=='CORT-S-190' and w['status']=='remeasure'
               and w['best_shifts']==[-1] for w in inv_windows)
    path = tmp/'invalid.csv'
    for invalid in ['A,1,1\nA,1,2','A,1,nan','A,1,-2','A,1,2,extra','A,1']:
        path.write_text('core,year,width\n'+invalid+'\n')
        run('ring_shift.py', path, '--out',tmp/'bad',success=False)
        assert not (tmp/'bad').exists()
    run('ring_shift.py',tmp/'measured.csv','--out',tmp/'measured',success=False)
    tree_checks(tmp)
    influence_checks(tmp)
    print('PASS: seven same-tree aliases, mixed radii weighting, tree map validation, two-tree coverage, '
          'linked conflicting interval, 20 deletion trials against five physical reruns and complete-support loss.')
    print(f'PASS: reconstructed 2 inputs, reproduced both export bundles, recalculated {count} windows; '
          'checked both signs, gaps, zeros, ties, flat signal, no peers, bad records and output reuse.')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as temp:
        verify(Path(temp))
