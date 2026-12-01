"""Independent form experiment. Symbols can share surface spelling."""
from collections import Counter

def weave(count):
    stanzas = [[0, 1, 2, 3]]
    for i in range(1, count):
        carry = stanzas[-1]
        fill = (2, 0) if i == count - 1 else (2 * i + 2, 2 * i + 3)
        stanzas.append([carry[1], fill[0], carry[3], fill[1]])
    return stanzas

if __name__ == '__main__':
    for count in range(2, 101):
        grid = weave(count)
        assert list(Counter(i for row in grid for i in row).values()) == [2] * (2 * count)
        assert all(a[1::2] == b[::2] for a, b in zip(grid, grid[1:]))
        assert grid[-1][-1] == grid[0][0]
        assert grid[-1][1] == grid[0][2]
    print("Closed forms from 2 to 100 stanzas: every identity has exactly two uses.")
    grid = weave(3)
    print("Hand oracle ABCD / BEDF / ECFA:", grid)
    assert grid == [[0,1,2,3], [1,4,3,5], [4,2,5,0]]
    source = ["Rain.","Rain.","C","D","E","F"]
    local = {(1,0):"Rain?"}
    source[1] = "Rain!"
    reading = [[local.get((s,l),source[i]) for l,i in enumerate(row)] for s,row in enumerate(grid)]
    assert reading[0][0] == reading[2][3] == "Rain."
    assert reading[0][1] == "Rain!" and reading[1][0] == "Rain?"
    print("Equal spellings survived an independent source edit and a pinned echo:", reading)
