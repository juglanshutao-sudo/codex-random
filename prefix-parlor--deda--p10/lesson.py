"""Post-round comparison. Every line is computed from the receipt and house edition."""
from engine import HOUSE

def outlook(book, prefix, letter):
    child = prefix + letter
    if child in book.words:
        return 'closes'
    if child not in book.edges:
        return 'unknown'
    return 'forced win' if not book.winning(child) else 'forced loss'

def example_line(book, prefix, letter):
    """One optimal no-bluff sequence, with alphabetical tie-breaking."""
    fragment = prefix + letter
    if fragment not in book.words and fragment not in book.edges:
        return ''
    continuation = []
    while fragment not in book.words:
        letters = sorted(book.edges[fragment])
        forcing = [c for c in letters if outlook(book, fragment, c) == 'forced win']
        delaying = [c for c in letters if fragment+c not in book.words]
        c = (forcing or delaying or letters)[0]
        continuation.append(c.upper())
        fragment += c
    steps = ' '.join(continuation)
    return (steps+' -> ' if steps else '')+fragment.upper()

def comparison(game, query=''):
    """Resolve an explicitly selected replay event or find an instructive letter."""
    sealed = game.number if game.phase in ('interval','over') else game.number-1
    parts = query.split()
    if len(parts)>2 or not all(v.isascii() and v.isdecimal() and len(v)<=3 for v in parts):
        raise ValueError('Use compare, compare ROUND, or compare ROUND MOVE.')
    round_no = int(parts[0]) if parts else None
    move_no = int(parts[1]) if len(parts)==2 else None
    if not sealed or (round_no is not None and not 1<=round_no<=sealed):
        raise ValueError('Choose a sealed round. Live decisions stay hidden.')
    events = []
    for number in (range(1,sealed+1) if round_no is None else [round_no]):
        for index, event in enumerate((e for e in game.events if e[0]==number),1):
            _, actor, action, fragment, _ = event
            if not action.startswith('+ ') or (move_no is not None and index!=move_no):
                continue
            prefix, letter = fragment[:-1], fragment[-1]
            actual = outlook(HOUSE,prefix,letter)
            options = sorted(HOUSE.edges.get(prefix, set())-{letter})
            rank = {'forced win':3,'forced loss':2,'closes':1,'unknown':0}
            alternate = max(options, key=lambda c:rank[outlook(HOUSE,prefix,c)], default=None)
            improvement = alternate is not None and rank[outlook(HOUSE,prefix,alternate)]>rank[actual]
            difference = bool(game.guest and outlook(game.guest.memory,prefix,letter)!=actual)
            priority = (difference and improvement, difference, improvement, actor=='Ada',number,index)
            events.append((priority,number,index,actor,prefix,letter,alternate))
    if not events:
        raise ValueError('Choose a letter-setting move from replay N. Challenges and verdicts are not letter moves.')
    _, number, index, actor, prefix, letter, alternate = max(events,key=lambda e:e[0])
    lines = [f'ROUND {number:02}  /  MOVE {index:02}  /  {actor}',
             f'Rack before the move: {prefix.upper() or "(empty)"}.',
             'Assume both seats use the indicated book and never bluff.']
    for label, c in [('PLAYED',letter),('ALTERNATIVE',alternate)]:
        if c is None:
            lines.extend(['', 'No other listed continuation from this rack.'])
            continue
        lines.extend(['',f'{label}  +{c.upper()}   {prefix.upper()}{c.upper()}'])
        views = [('Ada',game.guest.memory),('House',HOUSE)] if game.guest else [('House',HOUSE)]
        for name,book in views:
            value=outlook(book,prefix,c)
            outcome={'closes':'writer loses immediately','unknown':'no known word on this branch',
                     'forced win':'writer can force a win','forced loss':'opponent can force a win'}[value]
            lines.append(f'  {name}: {outcome}.')
            path=example_line(book,prefix,c)
            if path:
                lines.append(f'    Sample: {path}')
    return lines
