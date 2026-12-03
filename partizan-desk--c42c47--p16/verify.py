"""Exhaustive day-two study and end-to-end checks. Uses only stdlib."""
import argparse
import csv
import gzip
import io
import json
from collections import Counter
from itertools import combinations_with_replacement, product
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from game import Arena, Budget
from oracle import difference_tree
from notation import Book

ROOT = Path(__file__).resolve().parent


def day_two(a):
    z = a.zero
    parents = [z,a.node([z],[]),a.node([],[z]),a.node([z],[z])]
    sets = [[x for i,x in enumerate(parents) if mask & (1 << i)] for mask in range(16)]
    return [a.node(l,r) for l,r in product(sets, repeat=2)]


def reachable(a, g):
    seen, todo = set(), [g]
    while todo:
        g = todo.pop()
        if g not in seen:
            seen.add(g)
            left, right = a.nodes[g]
            todo.extend(left+right)
    return seen


def exhaustive(raw_file):
    a = Arena(Budget(2000000))
    games = day_two(a)
    assert len(set(games)) == 256
    canon = {g:a.canonical(g) for g in games}
    for g, c in canon.items():
        assert a.canonical(c)==c
        assert difference_tree(a.nodes, g, c)[0] == '='
    relations, outcomes = Counter(), Counter()
    records = io.StringIO()
    writer=csv.writer(records, lineterminator='\n')
    writer.writerow(['G_mask16','H_mask16','recursive','explicit','tree_visits'])
    tree_visits = 0
    for i, g in enumerate(games):
        for j, h in enumerate(games):
            order=a.compare(g,h)
            tree, visits=difference_tree(a.nodes,g,h)
            writer.writerow([i,j,order,tree,visits])
            assert order==tree, (i,j,tree,order)
            assert (order=='=')==(canon[g]==canon[h]), (i,j)
            tree_visits += visits
            relations[order] += 1
        outcomes[a.outcome(g)] += 1
    raw = records.getvalue().encode('ascii')
    if raw_file:
        with raw_file.open('xb') as binary:
            with gzip.GzipFile(filename='',mode='wb',mtime=0,fileobj=binary) as f:
                f.write(raw)
    values = sorted(set(canon.values()),key=lambda g:(len(a.label(g)),a.label(g)))
    contexts=[a.zero,a.integer(-1),a.integer(1),a.node([a.zero],[a.zero])]
    witnesses = []
    for g, h in combinations_with_replacement(values,2):
        if g==h or a.outcome(g)!=a.outcome(h):
            continue
        for c in contexts:
            left,right=a.outcome(a.add(g,c)),a.outcome(a.add(h,c))
            if left!=right:
                witnesses.append([a.label(x) for x in (g,h,c)]+[a.outcome(g),left,right])
                break
    assert ['1','2','-1','L','P','L'] in witnesses
    return dict(birthday_max=2, raw_dag_size_max=max(len(reachable(a,g)) for g in games),
                raw_forms=len(games),values=len(values),pairs=len(games)**2,
                tree_visits=tree_visits,relations=dict(relations),outcomes=dict(outcomes),
                canonical_equivalence_failures=0,comparison_failures=0,
                distinct_same_outcome_pairs=sum(g!=h and a.outcome(g)==a.outcome(h)
                    for g,h in combinations_with_replacement(values,2)),
                separated_pairs=len(witnesses), contexts=[a.label(x) for x in contexts],
                witnesses=witnesses)


def cli(*args, code=0):
    proc=subprocess.run([sys.executable,'-B',str(ROOT/'desk.py'),'--json',*map(str,args)],
                        cwd=ROOT,capture_output=True,text=True)
    assert proc.returncode==code, (args,proc.returncode,proc.stderr)
    return json.loads(proc.stdout if code==0 else proc.stderr)


def boundary():
    wb=['--book','examples/workbook.pzn']
    match=cli(*wb,'compare','蓝一','蓝二','--context','红一')
    assert [x['outcome'] for x in match['games'].values()]==['L','L','P','L']
    assert match['relation']=='<'
    for game, value in [('岔门','1'),('右岔门','-1')]:
        r=cli(*wb,'inspect',game)
        assert r['games']['G']['canonical']==value
        assert any(len(s.get('inserted',[]))==2 for s in r['steps'])
    ticket=cli(*wb,'inspect','令牌')
    assert set(s['rule'] for s in ticket['steps'])=={'equivalent','dominated','reversible'}
    assert cli('compare','*+*','1-1')['relation']=='='
    assert cli('compare','*','0')['relation']=='||'
    assert cli('inspect','{|0}')['games']['G']['outcome']=='R'
    expected=cli('inspect','{0,*,1|-1,*}')
    reversed_=cli('inspect','{1,*,0|*,-1}')
    assert expected==reversed_
    for bad in ('{0|','{0,|}','unknown','0 @',''):
        assert cli('inspect',bad,code=2)['status']=='input_error'
    assert '东门 → 西门 → 东门' in cli('--book','examples/cycle.pzn','inspect','0',code=2)['message']
    assert cli('--budget','2','inspect','*',code=3)['status']=='resource_limit'
    assert cli('inspect','9'*10000,code=3)['status']=='resource_limit'
    with TemporaryDirectory() as tmp:
        f=Path(tmp)/'report.json'
        proc=subprocess.run([sys.executable,'-B','desk.py','--book','examples/workbook.pzn',
                             '--json','--output',str(f),'inspect','令牌'],cwd=ROOT)
        assert proc.returncode==0
        assert json.loads(f.read_text())==ticket
        assert cli('--output',f,'inspect','*',code=2)['status']=='input_error'
        assert json.loads(f.read_text())==ticket
    return {'context_witness':match['relation'],'both_multi_option_bypasses':True,
            'canonical_reordering':'identical report','classes':['L','R','N','P'],
            'export_reopen_protection':'identical JSON before and after collision',
            'invalid_input_exit':2,'budget_exit':3,'integer_guard_exit':3}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--raw',type=Path,help='write all pairs to a new compressed CSV')
    args=parser.parse_args()
    print(json.dumps({'cli':boundary(),'exhaustive':exhaustive(args.raw)},indent=2,ensure_ascii=False))
