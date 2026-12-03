from geometry import loose_parts, project_edge

print("10..30 mm opening at depth 20, eye x=20 at distance 80")
print([project_edge(x, 20, 80, 20) for x in [10, 30]])
assert [project_edge(x,20,80,20) for x in [10,30]] == [12,28]
rows = ['#####','#...#','#.#.#','#...#','#####']
print("material islands (0-based cells)", loose_parts(rows))
assert loose_parts(rows) == [[(2,2)]]
