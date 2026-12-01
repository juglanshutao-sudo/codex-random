"""Single-sow risk sketch. The mover's ring explicitly omits the rival store."""

def probe(pits, source, mover):
    target = mover * 7 + 6
    ring = [i for i in range(14) if i != 19 - target]
    result = list(pits)
    count, result[source] = result[source], 0
    origin = ring.index(source)
    for step in range(1, count + 1):
        last = ring[(origin + step) % 13]
        result[last] += 1
    again = last == target
    if not all(sum(result[i:i+6]) for i in (0, 7)):
        for i in (0, 7):
            result[i+6] += sum(result[i:i+6])
            result[i:i+6] = [0] * 6
        again = False
    return result, again

if __name__ == "__main__":
    initial = [4] * 6 + [0] + [4] * 6 + [0]
    board, again = probe(initial, 2, 0)
    assert again and board == [4,4,0,5,5,5,1,4,4,4,4,4,4,0]
    print("Classic S3 -> South again, South store 1.")
    board, again = probe([0,0,0,0,0,1,4,3,2,0,0,0,1,7], 5, 0)
    assert not again and board == [0]*6+[5]+[0]*6+[13]
    print("S6 into store empties South; North sweeps 6. Final 5-13.")
    board, again = probe([15,1,0,0,0,0,0,1,0,0,0,0,0,3], 0, 0)
    assert sum(board) == 20 and board[13] == 3 and board[1] == 3
    print("15-seed sow passes North store untouched and resumes on South.")
