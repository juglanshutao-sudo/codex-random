"""One-turn adjudication for international draughts, FMJD Annex 1."""
from dataclasses import dataclass

DIRECTIONS = ((-1, -1), (-1, 1), (1, -1), (1, 1))
DEFAULT_LIMIT = 100_000


def coordinates(square):
    row, offset = divmod(square - 1, 5)
    return row, 2 * offset + (1 - row % 2)


def rays(square):
    row, col = coordinates(square)
    for dy, dx in DIRECTIONS:
        ray = []
        y, x = row + dy, col + dx
        while 0 <= y < 10 and 0 <= x < 10:
            ray.append(1 + 5 * y + x // 2)
            y, x = y + dy, x + dx
        yield tuple(ray)


RAYS = {n: tuple(rays(n)) for n in range(1, 51)}
BALLAST = '#'
SIDE = {'white': 'w', 'black': 'b'}
OTHER = {'white': 'black', 'black': 'white'}


@dataclass(frozen=True)
class Position:
    cells: str  # 1-indexed dark squares, with a sentinel at zero
    turn: str

    @classmethod
    def read(cls, data):
        if not isinstance(data, dict) or set(data) != {'turn', 'rows'}:
            raise ValueError('position requires exactly turn and rows')
        turn, rows = data['turn'], data['rows']
        if not isinstance(turn, str) or turn not in SIDE:
            raise ValueError('turn must be white or black')
        if not isinstance(rows, list) or len(rows) != 10:
            raise ValueError('rows must contain 10 strings')
        cells = [BALLAST]
        for y, row in enumerate(rows):
            if not isinstance(row, str) or len(row) != 10:
                raise ValueError(f'row {y+1} must have 10 characters')
            for x, piece in enumerate(row):
                if (x + y) % 2 == 0:
                    if piece != '#':
                        raise ValueError(f'row {y+1}, column {x+1}: light square requires #')
                elif piece not in '.wWbB':
                    raise ValueError(f'row {y+1}, column {x+1}: unknown piece')
                elif (y == 0 and piece == 'w') or (y == 9 and piece == 'b'):
                    raise ValueError(f'row {y+1}: a man ending a turn here must be crowned')
                else:
                    cells.append(piece)
        board = ''.join(cells)
        if max(board.lower().count('w'), board.lower().count('b')) > 20:
            raise ValueError('maximum 20 pieces of each colour')
        return cls(board, turn)

    def data(self):
        rows = [['#'] * 10 for _ in range(10)]
        for n in RAYS:
            y, x = coordinates(n)
            rows[y][x] = self.cells[n]
        return {'turn': self.turn, 'rows': [''.join(r) for r in rows]}


@dataclass(frozen=True, order=True)
class Move:
    path: tuple
    victims: tuple

    def data(self):
        return {'path': list(self.path), 'victims': list(self.victims)}


class BudgetExceeded(Exception):
    def __init__(self, limit):
        self.limit = limit
        super().__init__(f'search stopped after {limit} capture-prefix nodes')


def hops(board, origin, current, piece, taken):
    """Only the original square is vacated; victims are still obstacles."""
    for ray in RAYS[current]:
        reach = ray if piece.isupper() else ray[:2]
        victim = None
        for i, square in enumerate(reach):
            other = '.' if square == origin else board[square]
            if other == '.':
                if victim is not None:
                    yield square, victim
                elif piece.islower():
                    break
            elif (other.lower() == piece.lower() or victim is not None or
                  square in taken or (piece.islower() and i != 0)):
                break
            else:
                victim = square


def quiet_destinations(board, origin, piece):
    for i, ray in enumerate(RAYS[origin]):
        if piece.islower() and (i < 2) != (piece == 'w'):
            continue
        for square in ray if piece.isupper() else ray[:1]:
            if board[square] != '.':
                break
            yield square


@dataclass
class Ruling:
    legal: tuple
    maximum: int
    visited: int


def enumerate_moves(pos, limit=DEFAULT_LIMIT):
    if type(limit) is not int or limit < 1:
        raise ValueError('node limit must be a positive integer')
    board = pos.cells
    if SIDE[OTHER[pos.turn]] not in board.lower():
        return Ruling((), 0, 0)
    origins = [n for n in RAYS if board[n].lower() == SIDE[pos.turn]]
    visited, maximum = 0, 0
    best = []

    def visit(origin, piece, path, taken):
        nonlocal visited, maximum
        if visited >= limit:
            raise BudgetExceeded(limit)
        visited += 1
        extended = False
        for end, victim in hops(board, origin, path[-1], piece, taken):
            extended = True
            visit(origin, piece, path + (end,), taken + (victim,))
        if not extended and taken and len(taken) >= maximum:
            if len(taken) > maximum:
                best.clear()
                maximum = len(taken)
            best.append(Move(path, taken))

    for origin in origins:
        visit(origin, board[origin], (origin,), ())
    if not maximum:
        best = [Move((n, dest), ()) for n in origins
                for dest in quiet_destinations(board, n, board[n])]
    return Ruling(tuple(sorted(best)), maximum, visited)


def validate_path(path):
    if not isinstance(path, (tuple, list)) or not 2 <= len(path) <= 21:
        raise ValueError('path requires 2–21 square numbers, including the origin')
    if any(type(n) is not int or not 1 <= n <= 50 for n in path):
        raise ValueError('path squares must be integers in 1–50')
    return tuple(path)


def frames(pos, move):
    """Materialise verified moves. Frames show victims until the turn settles."""
    cells = list(pos.cells)
    piece = cells[move.path[0]]
    trace = []
    for i, (start, end) in enumerate(zip(move.path, move.path[1:])):
        cells[start], cells[end] = '.', piece
        trace.append({'from': start, 'to': end,
                      'victim': move.victims[i] if move.victims else None,
                      'pending_removal': list(move.victims[:i+1]),
                      'rows': Position(''.join(cells), pos.turn).data()['rows']})
    for victim in move.victims:
        cells[victim] = '.'
    final = move.path[-1]
    crowned = (piece == 'w' and final <= 5) or (piece == 'b' and final >= 46)
    if crowned:
        cells[final] = piece.upper()
    return {'frames': trace, 'promoted': crowned,
            'after': Position(''.join(cells), OTHER[pos.turn]).data()}


def adjudicate(pos, path, limit=DEFAULT_LIMIT):
    path = validate_path(path)
    result = enumerate_moves(pos, limit)
    answer = {'path': list(path), 'maximum': result.maximum, 'nodes': result.visited}
    for move in result.legal:
        if move.path == path:
            return dict(answer, status='accepted', move=move.data(), **frames(pos, move))
    # Keep the accepted alternative that follows the attempted route furthest.
    matching = result.legal
    witness = matching[0].data() if matching else None
    prefixes = []
    for length, landing in enumerate(path, 1):
        matching = [m for m in matching
                    if len(m.path) >= length and m.path[length-1] == landing]
        example = matching[0].data() if matching else None
        if example:
            witness = example
        prefixes.append({'prefix': list(path[:length]), 'completions': len(matching),
                         'complete': any(len(m.path) == length for m in matching),
                         'next_landings': sorted({m.path[length] for m in matching
                                                  if len(m.path) > length}),
                         'witness': example})

    def reject(reason, **details):
        return dict(answer, status='rejected', reason=reason, witness=witness,
                    prefixes=prefixes, **details)

    if not result.legal:
        return reject('no_legal_move')
    piece = pos.cells[path[0]]
    if piece.lower() != SIDE[pos.turn]:
        return reject('wrong_origin')
    if path[1] in quiet_destinations(pos.cells, path[0], piece):
        if result.maximum:
            return reject('capture_required', step=1, captured=0)
        # An accepted quiet move was already returned above. Its first segment
        # completes the turn, so only the appended second segment is invalid.
        return reject('after_quiet_move', step=2, captured=0)
    taken = ()
    for step, (start, end) in enumerate(zip(path, path[1:]), 1):
        options = dict(hops(pos.cells, path[0], start, piece, taken))
        if end not in options:
            return reject('illegal_hop', step=step, captured=len(taken),
                          legal_jump_landings=sorted(options))
        taken += (options[end],)
    further = list(hops(pos.cells, path[0], path[-1], piece, taken))
    if further:
        return reject('must_continue', captured=len(taken),
                      legal_jump_landings=sorted(n for n, _ in further))
    return reject('short_capture', captured=len(taken), victims=list(taken))
