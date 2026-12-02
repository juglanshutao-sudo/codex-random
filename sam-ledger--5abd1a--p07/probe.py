"""V0 hand-calculated coordinate example with synthetic positions only."""


def probe(ops, start):
    query = 0
    pos = start
    blocks = []
    for length, operation in ops:
        if operation in "MI=XS":
            query += length
        if operation in "M=X":
            blocks.append((pos, pos + length))
        if operation in "MDN=X":
            pos += length
    return query, pos, blocks


if __name__ == "__main__":
    observed = probe([(1,"S"),(2,"M"),(3,"N"),(1,"I"),(1,"="),(1,"D"),(1,"X")], 0)
    expected = (6, 8, [(0, 2), (5, 6), (7, 8)])
    assert observed == expected, (observed, expected)
    print("query bases, end0, observed blocks:", observed)
    print("Hand-placed aligned columns at SAM positions 1, 2, 6, 8 agree.")
