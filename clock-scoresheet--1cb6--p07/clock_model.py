"""Conservation of one player's clock between consecutive observed anchors."""
from collections import Counter
import re

from pgn_reader import US


def seconds(us):
    """Return exact decimal seconds for interoperable tabular and JSON export."""
    if us is None:
        return None
    sign = '-' if us < 0 else ''
    whole, fraction = divmod(abs(us), US)
    return sign + (f'{whole}.{fraction:06d}'.rstrip('0') if fraction else str(whole))


def control(raw):
    if not raw or raw == '?':
        return 'unknown', None, None
    if raw == '-':
        return 'untimed', None, None
    match = re.fullmatch(r'(\d{1,9})(?:\+(\d{1,9}))?', raw)
    if match:
        base, inc = match.groups()
        return ('fischer' if inc and int(inc) else 'fixed'), int(base) * US, int(inc or 0) * US
    if ':' in raw or '/' in raw:
        return 'staged', None, None
    if raw.startswith('*'):
        return 'hourglass', None, None
    return 'unsupported', None, None


def unique(move, name):
    values = move.readings.get(name, set())
    return next(iter(values)) if len(values) == 1 else None


def reconstruct(game, opening='auto', tolerance=0, resolve_residual=False):
    raw = game.headers.get('TimeControl')
    kind, base, inc = control(raw)
    if opening == 'auto':
        # An explicit setup can be an excerpt. Lichess online openings use a
        # separate countdown in some formats. A Site link may also name a broadcast.
        online = re.fullmatch(r'https?://(?:www\.)?lichess\.org/(?:game/)?[A-Za-z0-9]{8}/?',
                              game.headers.get('Site', ''))
        opening = 'observed' if 'FEN' in game.headers or online else 'base'
    anchors = {side: ((0, base) if opening == 'base' and base is not None else None)
               for side in ('white', 'black')}
    pending = {'white': [], 'black': []}
    rows, spans, issues = [], [], []
    for ply, move in enumerate(game.moves, 1):
        side = move.side
        clk, emt = unique(move, 'clk'), unique(move, 'emt')
        row = dict(ply=ply, move=move.number, side=side, san=move.san, line=move.line,
                   clock_s=seconds(clk), emt_s=seconds(emt), elapsed_s=seconds(emt),
                   basis='emt' if emt is not None else 'unknown', reason='missing_clock', interval=None,
                   issues=[i['code'] for i in move.issues])
        rows.append(row)
        issues.extend(dict(ply=ply, **i) for i in move.issues)
        if inc is None:
            row['reason'] = 'control_' + kind
            continue
        pending[side].append(ply)
        if clk is None:
            continue
        anchor = anchors[side]
        members, pending[side] = pending[side], []
        anchors[side] = (ply, clk)
        if anchor is None:
            for member in members:
                rows[member - 1]['reason'] = 'no_start_anchor'
            continue
        prev, before = anchor
        elapsed = before + len(members) * inc - clk
        span = dict(id=len(spans) + 1, side=side, anchor_ply=prev, end_ply=ply, plies=members,
                    before_s=seconds(before), after_s=seconds(clk), increment_s=seconds(inc),
                    delta_s=seconds(elapsed), status='single' if len(members) == 1 else 'aggregate')
        spans.append(span)
        for member in members:
            r = rows[member - 1]
            r['interval'] = span['id']
            r['reason'] = span['status']
        if elapsed < 0:
            span['status'] = 'inconsistent'
            for member in members:
                rows[member - 1]['reason'] = 'clock_gain'
            row['issues'].append('clock_gain')
            issues.append(dict(code='clock_gain', ply=ply, interval=span['id'], delta_s=seconds(elapsed)))
            continue
        reported = [m for m in members if unique(game.moves[m - 1], 'emt') is not None]
        unknown = [m for m in members if unique(game.moves[m - 1], 'emt') is None]
        total = sum(unique(game.moves[m - 1], 'emt') for m in reported)
        residual = elapsed - total
        if not reported:
            check = 'absent'
        elif (not unknown and abs(residual) > tolerance) or residual < -tolerance:
            check = 'conflict'
            code = 'emt_disagreement' if len(members) == 1 else 'interval_emt_disagreement'
            row['issues'].append(code)
            issues.append(dict(code=code, ply=ply, interval=span['id'], emt_minus_clock_s=seconds(-residual)))
        else:
            check = 'partial' if unknown else 'complete'
        span['emt_check'] = dict(status=check, reported_plies=reported, unreported_plies=unknown,
                                 reported_s=seconds(total), residual_s=seconds(residual))
        if resolve_residual and check == 'partial' and len(unknown) == 1 and residual >= 0:
            remaining = rows[unknown[0] - 1]
            if not any(rows[m - 1]['issues'] for m in members):
                remaining.update(basis='interval_residual', elapsed_s=seconds(residual),
                                 reason='sole_unreported_move')
        if len(members) == 1 and emt is None:
            row.update(basis='clock', elapsed_s=seconds(elapsed))
    return dict(headers=game.headers, control=dict(raw=raw, kind=kind, base_s=seconds(base),
                    increment_s=seconds(inc), opening=opening), rows=rows, intervals=spans,
                issues=issues, coverage=dict(Counter(row['basis'] for row in rows)))
