"""Compare the printer against independent exhaustive placement and CPython."""
import ast
import json
import random
import time

from binding import Grammar, exhaustive, witnesses
from optimal import minimum

def make_tree(rng, n):
    if n == 0:
        return rng.choice('abc')
    if rng.randrange(4) == 0:
        return ('~', make_tree(rng, n-1))
    k = rng.randrange(n)
    return (rng.choice(('+', '@', '**')), make_tree(rng,k), make_tree(rng,n-1-k))

def nested(n):
    t = 'a'
    for i in range(n):
        t = ('+', 'a', t)
    return t

def cp_tree(n):
    if isinstance(n, ast.Name):
        return n.id
    if isinstance(n, ast.UnaryOp):
        return ('-', cp_tree(n.operand))
    return ({ast.Add:'+', ast.Pow:'**'}[type(n.op)], cp_tree(n.left), cp_tree(n.right))

def measure():
    rng = random.Random(11841)
    comparisons = deletion_checks = 0
    for _ in range(120):
        table = {'prefix':{'~':rng.randrange(3)}, 'infix':{
            op:[rng.randrange(3), rng.choice(('left','right'))] for op in ('+','@','**')}}
        grammar = Grammar(table)
        for n in range(1,9):
            t = make_tree(rng, n)
            text, _ = minimum(grammar, t)
            oracle, _ = exhaustive(grammar, t)
            assert text.count('(') == oracle.count('(') and grammar.parse(text) == t
            deletion_checks += len(witnesses(grammar,t,text))
            comparisons += 1
    table = {'prefix':{'-':25}, 'infix':{'**':[30,'right'],'+':[10,'left']}}
    grammar = Grammar(table)
    py_cases = ('-a**b','a**-b','(-a)**b','a**b**c','(a**b)**c',
                'a+-b**-c','-(a+b)**c','a+(b+c)','(-a+b)**-c')
    for expr in py_cases:
        t = cp_tree(ast.parse(expr,mode='eval').body)
        assert t == grammar.parse(expr)
        text, _ = minimum(grammar,t)
        assert cp_tree(ast.parse(text,mode='eval').body) == t
    scaling = []
    for n in (8,11,14,32,64,120):
        tree = nested(n)
        start = time.perf_counter()
        text, states = minimum(grammar,tree)
        dp_time = time.perf_counter()-start
        assert grammar.parse(text) == tree and text.count('(') == n-1
        r = {'operators':n,'minimum_pairs':n-1,'dp_states':states,'dp_seconds':round(dp_time,6)}
        if n <= 14:
            start = time.perf_counter()
            other, r['enumerated_candidates'] = exhaustive(grammar,tree)
            assert other == text
            r['enumeration_seconds'] = round(time.perf_counter()-start,6)
        scaling.append(r)
    return {'seed':11841,'random_tables':120,'exact_comparisons':comparisons,
            'pair_deletion_checks':deletion_checks,'cpython_cases':len(py_cases),'scaling':scaling}

if __name__ == '__main__':
    print(json.dumps(measure(), indent=2))
