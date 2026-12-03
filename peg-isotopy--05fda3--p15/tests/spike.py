"""V0 isolation test, without UI or game data."""
def insert(path, a, b, c, pins):
    i = path.index(a)
    if i + 1 >= len(path) or path[i + 1] != b or frozenset((a,b,c)) in pins or c in path:
        return None
    return path[:i+1] + [c] + path[i+1:]

line = ['A', 'B']
detour = insert(line,'A','B','C',set())
assert detour == ['A','C','B'] and detour[:1]+detour[2:] == line
assert insert(line,'A','B','C',{frozenset('ABC')}) is None
assert insert(['C','D','A','B'],'A','B','C',set()) is None
geometry = ('seam','x','loop','x','seam')
assert (geometry,0) != (geometry,1)
print('free face: ACB -> AB; center pin: rejected; occupied corner: rejected; swapped overpass: distinct')
