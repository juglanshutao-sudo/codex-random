"""Small paper cases, kept separate from the production JS implementation."""
def survivors(edges, roots, cut):
    remaining = {k: v for k, v in edges.items() if k != cut}
    touched = set(roots)
    while True:
        old = len(touched)
        for u, v, side in remaining.values():
            if u in touched or v in touched:
                touched.update((u, v))
        if len(touched) == old:
            break
    return {k for k, (u, v, side) in remaining.items() if u in touched}

def prove_winner(edges, roots, turn):
    options = [k for k, (a,b,c) in edges.items() if c == turn]
    return any(not prove_winner({j:edges[j] for j in survivors(edges,roots,k)}, roots, 1-turn) for k in options)

cases = [
    ('two feet and a crossbar', {'a': (0,2,0),'b':(2,3,1),'c':(3,1,1)},[0,1],'a',{'b','c'}),
    ('bridge carrying fork', {'a': (0,1,0),'b':(1,2,1),'c':(1,3,0)},[0],'a',set()),
    ('grounded triangle cycle', {'a': (0,1,0),'b':(1,2,1),'c':(2,0,0)},[0],'b',{'a','c'}),
    ('one stem of each side', {'a': (0,1,0),'b':(0,2,1)},[0],'a',{'b'})]
for name,edges,roots,cut,want in cases:
    assert survivors(edges, roots, cut) == want
    print('OK', name, 'remaining',sorted(want))
assert not prove_winner(cases[-1][1],[0],0)
print('OK independent stalks: second player wins')
