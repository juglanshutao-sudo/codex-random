"""Feasibility probe. Independent readiness passes, whole beats."""
def resolve(cues):
    starts = {}
    for _ in cues:
        for name, source, anchor, accent in cues:
            if source is None:
                starts[name] = anchor
            elif source in starts:
                starts[name] = starts[source] + next(a for n, _, _, a in cues if n == source) + anchor
    return starts
relay = [('A',None,1,2), ('B','A',0,2), ('C','B',1,3), ('D',None,9,1)]
late = [('A',None,2,2), *relay[1:]]
cycle = [('A','C',0,2), *relay[1:]]
for case, cues, expected in [('base',relay,dict(A=1,B=3,C=6,D=9)), ('delay',late,dict(A=2,B=4,C=7,D=9)), ('cycle',cycle,dict(D=9))]:
    actual=resolve(list(reversed(cues)))
    assert actual==expected, (case,actual,expected)
    print(case, sorted(actual.items()))
