"""Two-note feasibility spike, independent of the shipped engine."""
def play(moves, order):
    board = [1, 0]
    melody, meters = [], []
    for move in moves:
        board[move] += 1
        loss, fired = 0, [0, 0]
        while any(x >= 2 for x in board):
            site = next(i for i in order if board[i] >= 2)
            board[site] -= 2
            board[1-site] += 1
            loss += 1
            fired[site] += 1
        melody.append(loss)
        meters.append(fired)
    return board, melody, meters

if __name__ == '__main__':
    for moves in ([0, 1], [1, 0]):
        left = play(moves, [0, 1])
        right = play(moves, [1, 0])
        assert left == right
        assert sum(left[0]) + sum(left[1]) == 3
        print(moves, 'board, loss, odometers =', left)
    assert play([0, 1], [0, 1])[:2] == ([1, 0], [1, 1])
    assert play([1, 0], [0, 1])[:2] == ([1, 0], [0, 2])
