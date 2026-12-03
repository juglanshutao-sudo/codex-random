import json
from itertools import product
from game import Arena
from oracle import difference_tree

a = Arena()
z = a.zero
games = [z, a.integer(1), a.integer(-1), a.node([z], [z])]
checks = []
for g, h in product(games, repeat=2):
    relation, visits = difference_tree(a.nodes, g, h)
    row = [a.label(g), a.label(h), a.compare(g, h), relation, visits]
    assert row[2] == relation, row
    checks.append(row)
assert a.canonical(a.add(games[3], games[3])) == z
assert a.canonical(a.add(games[1], games[2])) == z
assert a.compare(games[3], z) == '||'
print(json.dumps({'columns':['G','H','order','tree_order','tree_visits'],
                  'pairs':checks, 'balances':['* + * = 0','1 + (-1) = 0']},indent=2))
