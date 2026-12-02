import collections, hashlib, itertools, json, pathlib, subprocess, sys
project=pathlib.Path(sys.argv[1])
sha='f3e6ec908dfd86c0bee4d828e5d1956718cff6f0'
root='/workspace/lab-6f39c2'
tree=subprocess.check_output(['git','-C',root,'ls-tree','-r',sha,'--',project.name]).decode()
verified=0
for line in tree.splitlines():
    left,name=line.split('\t'); b=(project.parent/name).read_bytes()
    assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==left.split()[-1]
    verified+=1
print('verified snapshot Git blobs:',verified)
def command(name,*args):
    return json.loads(subprocess.check_output([sys.executable,'-B',name,*map(str,args)],cwd=project))
def margin(a,b):
    return sum(x>y for x in a for y in b)-sum(x<y for x in a for y in b)
def check(stock,d):
    pool=tuple(k for k,count in enumerate(stock,1) for _ in range(count))
    all_dice=set(itertools.combinations(pool,d))
    other=lambda die: tuple((collections.Counter(pool)-collections.Counter(die)).elements())
    pairs=changed=0
    for a,b in itertools.combinations(all_dice,2):
        if sum(a)!=sum(b): continue
        pairs+=1
        changed+=margin(a,b)!=margin(other(a),other(b))
    actual=command('stock.py',d,*stock)
    assert (pairs,changed)==(actual['edges'],actual['changed_edges'])
    w=actual['first_witness']
    if changed:
        expand=lambda v: tuple(k for k,count in enumerate(v,1) for _ in range(count))
        a,b=map(expand,[w['a'],w['b']]); ca,cb=map(expand,[w['complement_a'],w['complement_b']])
        assert ca==other(a) and cb==other(b) and sum(a)==sum(b)
        assert (margin(a,b),margin(ca,cb))==(w['before'],w['after'])
        print(' witness',a,b,'→',ca,cb,'margins',w['before'],w['after'])
    print(stock,'d=',d,'dice=',len(all_dice),'edges=',pairs,'changed=',changed)
for stock,d in [([2]*5,4),([1,1,3,2,1],3),([3]*4,5),([1,3,1,3,1],4),([0,2,2,1,3],4),([1],0)]:
    if d: check(stock,d)
for budget in (0,10,40):
    result=command('atlas.py','solve',2,3,budget,'--distinct')
    assert result['complement']['status']=='empty-domain' and 'sum' not in result['complement']
    print('empty-budget',budget,result['complement'])
r=command('atlas.py','solve',4,10,22,'--distinct')
assert r['complement']['status']=='verified'
print('feasible complement',r['complement']['sides'],r['complement']['sum'])
