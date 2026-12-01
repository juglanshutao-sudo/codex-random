"""A six-station toy lake. Count seeds that have any closed trail with two samples."""
from itertools import pairwise
from random import Random

LINKS = ('AB','BC','CD','DE','EF','AF','BE','CF')
CIRCUIT = ('AB','BC','CF','AF')

def possible(edges, place='A', bag=frozenset(), food=4):
    if food < 4 and place == 'A':
        return len(bag) == 2
    if not food:
        return False
    for edge in sorted(edges):
        if place in edge:
            dest = edge.replace(place, '')
            samples = bag | ({dest} if dest in 'BC' else set())
            if possible(edges-{edge}, dest, samples, food-1):
                return True
    return False

for protect in (False, True):
    fails = []
    for seed in range(256):
        rng = Random(seed)
        edges = {edge for edge in LINKS if rng.random() < 0.67}
        if protect:
            edges.update(CIRCUIT)
        if not possible(edges):
            fails.append(seed)
    print(f'protected={protect} valid={256-len(fails)}/256 first_failures={fails[:8]}')
