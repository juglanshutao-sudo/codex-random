"""Check numbered arrangements against a permutation oracle and a 40-leaf wall."""
from itertools import permutations
from math import factorial
from gallery import Gallery
from pq import initial, numbered_frontier, orient, reduce_tree

wall = Gallery([dict(id=key, title=key) for key in 'ABCD'])
wall.tree = orient(wall.tree, list('DCBA'))
wall.add('gold', ['B', 'C'])
assert wall.tree.frontier() == list('DCBA') and wall.tree.count() == 12

for n in range(4, 8):
    ids = list('ABCDEFG'[:n])
    constraints = [set('ABC'), set('CD')]
    tree = initial(ids)
    for required in constraints:
        tree = reduce_tree(tree, required)
    expected = {p for p in permutations(ids) if all(
        max(p.index(x) for x in required) - min(p.index(x) for x in required) + 1 == len(required)
        for required in constraints)}
    orders = [tuple(numbered_frontier(tree, i)) for i in range(tree.count())]
    assert len(orders) == len(expected) and set(orders) == expected
    reversed_tree = orient(tree, tree.frontier()[::-1])
    assert [tuple(numbered_frontier(reversed_tree, i)) for i in range(tree.count())] == orders
    print(n, len(orders), 'distinct, exhaustive, invariant under reorientation')
tree = initial([f'{i:02}' for i in range(40)])
assert numbered_frontier(tree, factorial(40) - 1) == tree.frontier()[::-1]
print('40!', factorial(40), 'last order direct access verified')
