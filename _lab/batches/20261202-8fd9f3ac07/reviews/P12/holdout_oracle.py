"""Independent holdout with new routes, sensors and noise. Run from the project directory."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json, copy, math, random, subprocess, sys

def call(*args):
    return subprocess.run([sys.executable, '-B', 'trail.py', *args], capture_output=True)

def run(*args):
    result=call(*args)
    assert result.returncode==0, result.stderr
    return json.loads(Path(args[-1]).read_bytes())

def save(path, data):
    path.write_text(json.dumps(data))

with TemporaryDirectory() as td:
    f=Path(td)
    d=run('generate',f/'original')
    model=run('train',f/'original',f/'model')
    # These node sequences do not occur in the project's nine templates.
    routes=['habeg','febah','defcb','gedh']
    nodes=d['network']['nodes']
    lookup={frozenset(v):k for k,v in d['network']['edges'].items()}
    novel=[]
    for i in range(16):
        rng=random.Random(99211+i)
        route=routes[i%4]
        points=[]
        for a,b in zip(route,route[1:]):
            p,q=nodes[a],nodes[b]
            count=max(2,math.ceil(math.dist(p,q)/7))
            for j in range(count):
                t=(j+.5)/count
                points.append(dict(x=round(p[0]+t*(q[0]-p[0])+rng.gauss(0,6),3),
                                   y=round(p[1]+t*(q[1]-p[1])+rng.gauss(0,6),3),
                                   label=lookup[frozenset((a,b))]))
        novel.append(dict(id='independent-'+str(i),source='formats reviewer synthetic route',split='test',points=points))
    d['traces']=[t for t in d['traces'] if t['split']=='train']+novel
    save(f/'novel',d)
    base=run('evaluate',f/'novel',f/'model',f/'base')
    edit=run('correct',f/'novel','train-000','2','lower0','review simulator route via h and a',f/'edit')
    new=run('train',f/'edit',f/'new')
    rep=run('evaluate',f/'edit',f/'new',f/'report')
    pred=run('match',f/'novel',f/'model','independent-0',f/'match1')
    assert edit['edits'][-1]['old']=='upper0' and rep['test_hash']==base['test_hash']
    assert call('evaluate',f/'edit',f/'model',f/'stale').returncode==2 and not (f/'stale').exists()
    assert call('correct',f/'novel','independent-0','0','lower0','cannot revise test',f/'bad').returncode==2
    labelfree=copy.deepcopy(d)
    for t in labelfree['traces']:
        if t['split']=='test':
            for p in t['points']:
                del p['label']
    save(f/'without-labels',labelfree)
    pred2=run('match',f/'without-labels',f/'model','independent-0',f/'match2')
    assert pred==pred2
    print('unseen routes',routes,'walks',len(novel),'held-out observations',rep['points'])
    for name,r in [('base',base),('retrained',rep)]:
        print(name,'nearest correct',sum(t['nearest_correct'] for t in r['traces']),
              'Viterbi correct',sum(t['viterbi_correct'] for t in r['traces']),
              'ambiguous',sum(t['ambiguous'] for t in r['traces']))
    print('unchanged test hash',rep['test_hash'],'exact label-free predictions')
    print('sigma/beta before/after',model['sigma_m'],model['beta_m'],new['sigma_m'],new['beta_m'])
    dup=copy.deepcopy(d['traces'][0])
    dup.update(id='reimported-under-new-id',split='test')
    d['traces'].append(dup)
    save(f/'leak',d)
    result=call('evaluate',f/'leak',f/'model',f/'leaked-report')
    print('renamed exact training-coordinate copy in test, evaluate exit',result.returncode)
    if result.returncode==0:
        print('reported as holdout',json.loads((f/'leaked-report').read_bytes())['traces'][-1]['trace'])
