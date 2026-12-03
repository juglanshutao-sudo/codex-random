from enumerate import graph, paths

blocked=graph(["..",".#"])
s=((0,0),(1,0))
assert "T+" not in blocked[s] and (0,1) in {b for _,b in blocked}
open_graph=graph(["..",".."])
goal=((0,0),(0,1))
assert open_graph[s]["T+"]==goal and goal!=goal[::-1]
assert len(paths(open_graph,goal)[goal[::-1]])==3
print("Corner occupied: destination free, rotation rejected. Clear corner: tail stays fixed.")
print("Swapped goal: 3 further moves minimum on an open 2×2 board.")
