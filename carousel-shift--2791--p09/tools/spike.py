"""V0 probes: alternate phase, multiple deliveries and an impossible deadline."""
from oracle import solve
samples = [
    ([0], [(5,5,5)]), ([0,None,3], [(4,5,10)]),
    ([0,None,3], [(5,5,11),(2,2,14)]), ([0], [(4,5,2)])]
for bridges, items in samples:
    level = dict(bridges=bridges, bags=[dict(start=s,exit=e,due=d) for s,e,d in items])
    report = solve(level)
    print(bridges, items, report)
    assert report['expanded'] < 50000 and (report['minimum'] or 0) < 20
    assert (report['minimum'] is None) == (len(items) == 1 and items[0][2] == 2)
