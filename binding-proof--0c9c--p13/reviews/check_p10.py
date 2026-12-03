"""Independent stack parser and exhaustive tree-group oracle for small trees."""
import importlib.util, itertools, json, random, re, sys
from pathlib import Path

TABLE={'prefix':{'?':0,'-':18},'infix':{'<<':[7,'left'],'>>':[7,'right'],'**':[19,'right'],'-':[13,'left']}}
def stack_parse(text):
    operands, ops = [], []
    def reduce():
        op,arity,_=ops.pop()
        args=operands[-arity:]
        del operands[-arity:]
        operands.append((op,*args))
    waiting=True
    for t in re.findall(r'[a-z]+|<<|>>|\*\*|[?()\-]',text):
        if t=='(':
            ops.append(('(',0,0))
        elif t==')':
            while ops[-1][0]!='(': reduce()
            ops.pop(); waiting=False
        elif waiting and t in TABLE['prefix']:
            ops.append((t,1,TABLE['prefix'][t]))
        elif not waiting and t in TABLE['infix']:
            p,assoc=TABLE['infix'][t]
            while ops and ops[-1][0]!='(' and ops[-1][2]>p: reduce()
            ops.append((t,2,p+(assoc=='left'))); waiting=True
        else:
            operands.append(t); waiting=False
    while ops: reduce()
    assert len(operands)==1
    return operands[0]

def variants(tree):
    if isinstance(tree,str): return [(0,tree)]
    op,*args=tree
    out=[]
    for parts in itertools.product(*(variants(a) for a in args)):
        n=sum(v[0] for v in parts)
        s=(op+' '+parts[0][1] if len(args)==1 else parts[0][1]+' '+op+' '+parts[1][1])
        out.extend([(n,s),(n+1,'('+s+')')])
    return out

def gen(r,n):
    if n==0:return r.choice('abc')
    if r.random()<.34: return (r.choice(list(TABLE['prefix'])),gen(r,n-1))
    left=r.randrange(n)
    return (r.choice(list(TABLE['infix'])),gen(r,left),gen(r,n-1-left))

def run(path):
    spec=importlib.util.spec_from_file_location('subject',path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    r=random.Random(20261202); counts=[0,0]
    for i in range(360):
        tree=gen(r,i%7)
        correct=min(n for n,s in variants(tree) if stack_parse(s)==tree)
        rep=m.report({'table':TABLE,'ast':json.loads(json.dumps(tree))})
        assert stack_parse(rep['expression'])==tree
        assert rep['minimum_pairs']==correct
        for w in rep['witnesses']:
            changed=stack_parse(w['without_pair'])
            assert changed!=tree and json.dumps(changed)==json.dumps(w['changed_ast'])
        counts[0]+=1; counts[1]+=len(rep['witnesses'])
    print(f'{counts[0]} independent optimum + round trip checks; {counts[1]} independent removal witnesses')
if __name__=='__main__':
    run(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'binding.py')
