"""Resolve plain numbered international draughts scores into exact legal paths."""
import re

from draughts import BudgetExceeded, Position, enumerate_moves, frames

LABEL = re.compile(r'([1-9][0-9]*)(\.{3}|\.)(.*)')
MOVE = re.compile(r'[0-9]{1,2}(?:-[0-9]{1,2}|(?:x[0-9]{1,2})+)')
NORMALIZE = str.maketrans({'×':'x', 'X':'x', '–':'-'})


def tokens(text):
    pending = None
    for line, row in enumerate(text.splitlines(), 1):
        for word in row.split():
            label = LABEL.fullmatch(word)
            if label:
                if pending:
                    raise ValueError(f'line {line}: two move labels before a move')
                num, dots, word = label.groups()
                pending = (int(num), 'white' if dots == '.' else 'black')
            if word:
                yield line, word, pending
                pending = None
    if pending:
        raise ValueError('move label without a following move')


def resolve_score(pos, text, base_ply, first_turn, limit):
    reports = []
    for line, token, label in tokens(text):
        ply = base_ply + len(reports) + 1
        round_no = 1 + (ply - 1 + (first_turn == 'black')) // 2
        if label and label != (round_no, pos.turn):
            raise ValueError(f'line {line}, ply {ply}: expected round {round_no}, {pos.turn}')
        normalized = token.translate(NORMALIZE)
        if not MOVE.fullmatch(normalized):
            raise ValueError(f'line {line}, ply {ply}: invalid notation {token!r}')
        capture = 'x' in normalized
        numbers = tuple(int(n) for n in normalized.split('x' if capture else '-'))
        if len(numbers) > 21 or not all(1 <= n <= 50 for n in numbers):
            raise ValueError(f'line {line}, ply {ply}: path outside supported range')
        try:
            ruling = enumerate_moves(pos, limit)
        except BudgetExceeded as exc:
            exc.args = (f'line {line}, ply {ply}: {exc}',)
            raise
        candidates = []
        for move in ruling.legal:
            if bool(move.victims) != capture:
                continue
            if len(numbers) == 2:
                matches = (move.path[0], move.path[-1]) == numbers
            else:
                matches = move.path == numbers
            if matches:
                candidates.append(move)
        info = {'line': line, 'ply': ply, 'turn': pos.turn, 'token': token}
        if len(candidates) != 1:
            return {'status':'score_rejected', 'resolved':reports, 'at':info,
                    'reason':'ambiguous' if candidates else 'no_matching_move',
                    'maximum':ruling.maximum, 'before':pos.data(),
                    'candidates':[m.data() for m in candidates],
                    'legal_moves':[m.data() for m in ruling.legal] if not candidates else []}
        move = candidates[0]
        reports.append(dict(info, move=move.data()))
        pos = Position.read(frames(pos, move)['after'])
    if not reports:
        raise ValueError('score contains no moves')
    return {'status':'score_verified', 'resolved':reports, 'after':pos.data()}
