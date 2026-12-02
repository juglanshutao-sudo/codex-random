"""Exercise public commands across processes and check frozen scores/paths against sklearn."""
import csv
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from sklearn.ensemble import IsolationForest
from isolator import digest, read_model, read_rows, single, walk
from prepare import FEATURES
from shift import load_queue

DATA = Path('data/cycles.csv')
EV = Path('evidence/v1')


def run(*args, ok=True):
    p = subprocess.run([sys.executable, 'shift.py', *map(str, args)], capture_output=True, text=True)
    if (p.returncode == 0) != ok:
        raise AssertionError((args, p.stdout, p.stderr))
    return p


def contents(p):
    return json.loads(p.read_bytes())


def check(d):
    model, queue, db = d/'model.json', d/'queue.json', d/'reviews.db'
    run('fit',DATA,model,'--train-end',1100,'--cal-end',1400)
    run('score',model,DATA,queue,'--select-future')
    run('evaluate',queue,d/'evaluation.json')
    run('compare',model,queue,1783,1428,d/'path.json','--tree',0)
    run('compare',model,queue,1783,1428,d/'all.json')
    run('compare',model,queue,1783,1783,d/'self.json')
    assert all(t['delta'] == 0 and t['first_divergence'] is None for t in contents(d/'self.json')['trees'])
    run('review',queue,db,1783,'investigate','Demo triage: compare against a cooler-20 cycle.')
    run('review',queue,db,1783,'expected','Demo closure: source profile records no pump leakage; cooler 100 and valve 90.')
    run('export',queue,d/'reviewed.csv','--database',db)
    for name in ['evaluation.json','model.json','queue.json','reviewed.csv','path.json']:
        assert (d/name).read_bytes() == (EV/name).read_bytes(), name
    m, mid = read_model(model)
    q = load_queue(queue)
    rows = read_rows(DATA,FEATURES)
    train = [(i,x) for i,l,x,_ in rows if i<=1100 and l=='0']
    cal = [(i,x) for i,l,x,_ in rows if 1100<i<=1400 and l=='0']
    test = [r for r in rows if r[0]>1400]
    assert digest(train) == m['train_digest'] and digest(cal) == m['calibration_digest']
    assert len(train)==200 and len(cal)==80 and len(test)==552
    assert m['mad_kind'][1]=='IQR'
    # Refit a native estimator, then use its own tree traversal and scoring for every later row.
    ref = IsolationForest(n_estimators=48, max_samples=64, random_state=73).fit([x for _,x in train])
    scores = {c['cycle']: c['iso_score'] for c in q['cases']}
    x = [r[2] for r in test]
    native = ref.score_samples(x)
    err = max(abs(scores[r[0]]+s) for r,s in zip(test,native))
    assert err < 2e-14
    for nodes, tree in zip(m['trees'], ref.estimators_):
        leaves = tree.apply(x)
        for y, leaf in zip(x, leaves):
            assert walk(nodes, [single(n) for n in y])[1]['leaf'] == leaf
    with (d/'reviewed.csv').open(newline='') as stream:
        exported = list(csv.DictReader(stream))
    assert len(exported)==552 and sum(bool(r['review_state']) for r in exported)==1
    assert exported[0]['review_revision']=='2' and exported[0]['review_state']=='expected'
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT count(*) FROM decisions').fetchone()[0] == 2
    # New unlabeled run with reused cycle number and changed values must not inherit an old decision.
    original = next(i[3] for i in test if i[0]==1783)
    copy = dict(original, label='', flow_mean='7.01')
    def make_csv(records):
        with (d/'case.csv').open('w', newline='') as file:
            w = csv.DictWriter(file,fieldnames=copy)
            w.writeheader()
            w.writerows(records)
    make_csv([copy])
    run('score',model,d/'case.csv',d/'new.json')
    run('export',d/'new.json',d/'new.csv','--database',db)
    with (d/'new.csv').open() as stream:
        assert next(csv.DictReader(stream))['review_state']==''
    run('evaluate',d/'new.json',d/'new-eval.json')
    assert contents(d/'new-eval.json')['overall']['iso']['unlabeled']==1
    for bad in [[copy,copy],[dict(copy,flow_mean='NaN')],[dict(copy,cycle=1400)],[dict(copy,flow_mean='1e100')]]:
        make_csv(bad)
        run('score',model,d/'case.csv',d/'new.json',ok=False)
    run('review',queue,db,7,'expected','absent',ok=False)
    run('compare',model,queue,1783,1428,d/'bad.json','--tree',99,ok=False)
    packet = contents(model)
    packet['model']['thresholds'][0]=0
    (d/'bad.json').write_text(json.dumps(packet))
    run('score',d/'bad.json',DATA,d/'bad-q.json','--select-future',ok=False)
    # Removing the entire future from the training invocation gives a byte-identical model.
    make_csv([r[3] for r in rows if r[0]<=1400])
    run('fit',d/'case.csv',d/'prefix.json','--train-end',1100,'--cal-end',1400)
    assert (d/'prefix.json').read_bytes()==model.read_bytes()
    return {'native_scores_checked':len(x),'native_leaf_ids_checked':len(x)*48,
            'max_abs_score_error':float(err),'prefix_only_model_identical':True,
            'training_rows':len(train),'calibration_rows':len(cal),'future_rows':len(x),
            'all_tree_comparison_count':len(contents(d/'all.json')['trees']),
            'reopened_csv_rows':len(exported),'feedback_revisions':2,
            'model_sha256':mid,'data_sha256':hashlib.sha256(DATA.read_bytes()).hexdigest()}


if __name__ == '__main__':
    with TemporaryDirectory() as folder:
        print(json.dumps(check(Path(folder)), indent=2))
