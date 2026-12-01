"""Small-instance specification by explicit relation saturation, with a V0 experiment."""
def relation(nodes, givens):
    eq = {(i, i) for i in range(len(nodes))}
    eq.update(givens)
    while True:
        before = len(eq)
        eq |= {(b, a) for a, b in eq}
        eq |= {(a, d) for a, b in eq for c, d in eq if b == c}
        eq |= {(i, j) for i, (f, xs) in enumerate(nodes)
               for j, (g, ys) in enumerate(nodes) if (f, len(xs)) == (g, len(ys))
               and all(pair in eq for pair in zip(xs, ys))}
        if len(eq) == before:
            return eq

if __name__ == "__main__":
    # Node i denotes f^i(a). Equalities of periods 3 and 5 also imply period 1.
    nodes = [('a', ())] + [('f', (i,)) for i in range(5)] + [('b', ())]
    pairs = relation(nodes, [(0, 3), (0, 5)])
    assert (0, 1) in pairs and (0, 6) not in pairs
    print("periods 3 and 5: f(a)=a follows; a=b does not")
    print(f"{len(nodes)} ground subterms, {len(pairs)} ordered equal pairs")
