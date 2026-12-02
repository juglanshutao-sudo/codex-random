"""Four pencil-marked tickets. Enumerate end states without the game engine."""
from collections import Counter

cards = ["OO", "O.", "XX", "X."]


def visit(row, path):
    if len(row) == 1:
        numbers = row[0]
        sheets = [cards[abs(n)-1][::1 if n > 0 else -1] for n in numbers]
        marks = Counter(a[1] for a, b in zip(sheets, sheets[1:]) if a[1] == b[0])
        print(" ".join(path), numbers, "O", marks["O"], "X", marks["X"])
        return
    for right in (False, True):
        work = row[::-1] if right else row
        for k in range(1, len(row)//2+1):
            next_row = list(work[k:])
            for j in range(k):
                next_row[j] = [-n for n in work[k-j-1][::-1]] + next_row[j]
            visit(next_row[::-1] if right else next_row, path+[("R" if right else "L")+str(k)])


visit([[1], [2], [3], [4]], [])
