"""Independent tiny coordinate-set oracle for a hand-worked 3-column fixture."""
from itertools import product
cells = set(product("ABC", (1, 2)))
def around(cell):
    return {p for p in cells if abs(ord(cell[0])-ord(p[0]))+abs(cell[1]-p[1]) == 1}
def hand_fixture():
    horizontal = {("A", 1), ("B", 1)}
    vertical = {("C", 1), ("C", 2)}
    empty = cells-horizontal-vertical
    places = {tuple(sorted((a,b))) for a in empty for b in around(a)&empty if a[1]==b[1]}
    pivots = {(a,b) for a in horizontal for b in around(a)&empty if a[0]==b[0]}
    assert places == {(("A",2),("B",2))}
    assert pivots == {(("A",1),("A",2)), (("B",1),("B",2))}
    print("3x2 fixture: A1-B1 (H), C1-C2 (V). H: one placement, two perpendicular pivots.")
    assert not cells-horizontal-vertical-{("A",2),("B",2)}
    print("A2-B2 fills the board. V has zero placements and zero pivots; H wins.")
if __name__ == '__main__':
    hand_fixture()
