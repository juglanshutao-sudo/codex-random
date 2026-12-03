"""Small independent hand-timed oracle; no application imports."""
board = [["A", "B"], ["C", "D", "E"]]
for period, expected in [(100, "D"), (150, "A")]:
    row = board[100 // period]
    selected = row[(200 - 100) // period]
    assert selected == expected
    print(f"{period} ms / lock at 100 / commit at 200 -> {selected}")
assert not (110 - 100 >= 20)
assert 200 >= len(board) * 100
print("110 ms bounce rejected; 200 ms row scan deadline reached")
