"""Check that a compact membership graph preserves a line-level cycle witness."""
from graphlib import CycleError, TopologicalSorter

# Person -> family for partners, family -> person for children.
edges = {('P1', 'F1'): (3, 12), ('F1', 'P2'): (6, 13),
         ('P2', 'F2'): (7, 16), ('F2', 'P1'): (4, 17)}
order = TopologicalSorter()
for (source, target), lines in edges.items():
    order.add(target, source)
try:
    tuple(order.static_order())
except CycleError as error:
    path = error.args[1]
    certificate = [edges[a, b] for a, b in zip(path, path[1:])]
    assert path[0] == path[-1] and len(certificate) == 4
    print('Closed alternating witness:', ' -> '.join(path))
    print('Four source-line pairs:', certificate)
else:
    raise AssertionError('missed cycle')
