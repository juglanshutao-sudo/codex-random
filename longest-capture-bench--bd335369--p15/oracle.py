"""Slow reference: try every destination on an independent 10-by-10 matrix."""

SQUARES = [(row, col) for row in range(10) for col in range(10)
           if (row + col) % 2]
NUMBER = {point: i for i, point in enumerate(SQUARES, 1)}


def complete_routes(rows, turn, *, remove_early=False):
    """Return {landing path: victims}, including short terminal captures."""
    own = 'w' if turn == 'white' else 'b'
    grid = [list(row) for row in rows]
    captures = {}
    quiet = {}

    def trace(at, piece, path, victims):
        extended = False
        row, col = at
        for end in SQUARES:
            dest_row, dest_col = end
            dy, dx = dest_row - row, dest_col - col
            span = abs(dy)
            if not span or span != abs(dx) or grid[dest_row][dest_col] != '.':
                continue
            sy, sx = dy // span, dx // span
            between = [(row + k * sy, col + k * sx) for k in range(1, span)]
            hits = [p for p in between if grid[p[0]][p[1]] != '.']
            new_path = path + (NUMBER[end],)
            if not hits and not victims:
                forward = -1 if own == 'w' else 1
                if piece.isupper() or (span == 1 and sy == forward):
                    quiet[new_path] = ()
            if len(hits) != 1 or (piece.islower() and span != 2):
                continue
            hit_row, hit_col = hits[0]
            target = grid[hit_row][hit_col]
            victim = NUMBER[hits[0]]
            if target.lower() == own or victim in victims:
                continue
            extended = True
            grid[row][col], grid[dest_row][dest_col] = '.', piece
            if remove_early:
                grid[hit_row][hit_col] = '.'
            trace(end, piece, new_path, victims + (victim,))
            grid[row][col], grid[dest_row][dest_col] = piece, '.'
            grid[hit_row][hit_col] = target
        if victims and not extended:
            captures[path] = victims

    for row, col in SQUARES:
        if grid[row][col].lower() == own:
            trace((row, col), grid[row][col], (NUMBER[row, col],), ())
    return captures or quiet


def legal(rows, turn):
    candidates = complete_routes(rows, turn)
    maximum = max(map(len, candidates.values()), default=0)
    return {p: v for p, v in candidates.items() if len(v) == maximum}


def diagram(pieces):
    matrix = [['#' if (r + c) % 2 == 0 else '.' for c in range(10)] for r in range(10)]
    for square, piece in pieces.items():
        r, c = SQUARES[square - 1]
        matrix[r][c] = piece
    return [''.join(row) for row in matrix]


if __name__ == '__main__':
    blocker = diagram({28: 'W', 22: 'b', 33: 'b'})
    proper = legal(blocker, 'white')
    premature = complete_routes(blocker, 'white', remove_early=True)
    print('Delayed removal:', sorted(proper.items()))
    print('Early removal (counterfactual):', sorted(premature.items()))
    assert all(len(v) == 1 for v in proper.values())
    assert max(map(len, premature.values())) == 2
    transit = legal(diagram({13: 'w', 8: 'b', 7: 'b'}), 'white')
    print('Transit promotion row:', transit)
    assert transit == {(13, 2, 11): (8, 7)}
    short = complete_routes(diagram({32: 'w', 27: 'b', 28: 'b', 18: 'b'}), 'white')
    print('Locally complete branches:', short)
    assert short == {(32, 21): (27,), (32, 23, 12): (28, 18)}
    print('V0 passed.')
