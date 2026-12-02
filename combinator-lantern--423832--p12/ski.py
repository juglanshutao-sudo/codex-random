"""Iterative reducer over unambiguous preorder strings (dot means application)."""
from string import ascii_lowercase

ATOMS = 'SKI' + ascii_lowercase
MAX_STEPS = 2048
MAX_NODES = 8191
MAX_SOURCE = 32768


def parse(source):
    if len(source) > MAX_SOURCE:
        raise ValueError(f'input exceeds {MAX_SOURCE} characters')
    frames = ['']
    openings = []
    leaves = 0
    for i, ch in enumerate(source, 1):
        if ch.isspace():
            continue
        if ch == '(':
            frames.append('')
            openings.append(i)
            continue
        if ch == ')':
            if len(frames) == 1:
                raise ValueError(f'unmatched ) at column {i}')
            term = frames.pop()
            openings.pop()
            if not term:
                raise ValueError(f'empty group at column {i}')
        elif ch in ATOMS:
            leaves += 1
            if 2 * leaves - 1 > MAX_NODES:
                raise ValueError(f'input exceeds {MAX_NODES} nodes')
            term = ch
        else:
            raise ValueError(f'unexpected {ch!r} at column {i}')
        frames[-1] = '.' + frames[-1] + term if frames[-1] else term
    if openings:
        raise ValueError(f'unclosed ( at column {openings[-1]}')
    if not frames[0]:
        raise ValueError('expected an expression')
    return frames[0]


def bounds(term):
    """Exclusive end of every subtree."""
    end = [0] * len(term)
    for i in range(len(term)-1, -1, -1):
        end[i] = end[end[i+1]] if term[i] == '.' else i+1
    return end


def display(term):
    end = bounds(term)
    out = []
    todo = [0]
    while todo:
        item = todo.pop()
        if isinstance(item, str):
            out.append(item)
        elif term[item] != '.':
            out.append(term[item])
        else:
            right = end[item+1]
            if term[right] == '.':
                todo.extend([')', right, ' (', item+1])
            else:
                todo.extend([right, ' ', item+1])
    return ''.join(out)


def choice(term, end, strategy):
    best = None
    for i in range(len(term)):
        for prefix in ('.I', '..K', '...S'):
            if term.startswith(prefix, i):
                candidate = (end[i], -i, i, prefix[-1])
                if strategy == 'normal':
                    return candidate[2:]
                if best is None or candidate < best:
                    best = candidate
                break
    return None if best is None else best[2:]


def path_to(end, pos):
    path = []
    i = 0
    while i != pos:
        right = end[i+1]
        if pos < right:
            path.append('L')
            i += 1
        else:
            path.append('R')
            i = right
    return ''.join(path)


def rewrite(term, end, i, rule, cap):
    if rule == 'I':
        result = term[i+2:end[i]]
    elif rule == 'K':
        result = term[i+3:end[i+3]]
    else:
        x = i+4
        y = end[x]
        z = end[y]
        target_size = len(term) + (end[z]-z) - 1
        if target_size > cap:
            return None, target_size
        arg = term[z:end[z]]
        result = '..' + term[x:y] + arg + '.' + term[y:z] + arg
    after = term[:i] + result + term[end[i]:]
    return after, len(after)


def run(initial, strategy='normal', steps=64, nodes=1023, visit=None):
    if strategy not in ('normal','applicative'):
        raise ValueError('unknown strategy')
    if not (0 <= steps <= MAX_STEPS and 1 <= nodes <= MAX_NODES):
        raise ValueError(f'allowed budgets: steps 0..{MAX_STEPS}, nodes 1..{MAX_NODES}')
    if len(initial) > nodes:
        raise ValueError(f'input requires {len(initial)} nodes, budget is {nodes}')
    proof = dict(format='lantern/1', initial=initial, strategy=strategy, steps=steps,
                 nodes=nodes, moves=[])
    seen = {initial: 0}
    term = initial
    while True:
        end = bounds(term)
        redex = choice(term, end, strategy)
        if redex is None:
            stop = {'kind':'normal-form'}
            break
        if len(proof['moves']) == steps:
            stop = {'kind':'step-limit'}
            break
        i, rule = redex
        path = path_to(end, i)
        after, size = rewrite(term, end, i, rule, nodes)
        if after is None:
            stop = {'kind':'node-limit', 'required':size}
            break
        proof['moves'].append([path, rule])
        if visit:
            visit(len(proof['moves']), path, rule, term, i, end[i], after)
        term = after
        if term in seen:
            stop = {'kind':'cycle', 'back_to':seen[term]}
            break
        seen[term] = len(proof['moves'])
    proof.update(final=term, stop=stop)
    return proof
