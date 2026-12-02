"""Independent replay kernel. Does not import the reducer, parser or selector."""
from string import ascii_lowercase


def demand(condition, message):
    if not condition:
        raise ValueError(message)


def decode(code):
    parts = []
    for ch in reversed(code):
        if ch == '.':
            demand(len(parts) >= 2, 'incomplete application in certificate')
            parts.append((parts.pop(), parts.pop()))
        else:
            demand(ch in 'SKI'+ascii_lowercase, 'bad atom in certificate')
            parts.append(ch)
    demand(len(parts) == 1, 'expected one initial term')
    return parts[0]


def encode(tree):
    out, stack = [], [tree]
    while stack:
        t = stack.pop()
        if isinstance(t, tuple):
            out.append('.')
            stack.extend((t[1], t[0]))
        else:
            out.append(t)
    return ''.join(out)


def head(t):
    match t:
        case ((('S', x), y), z):
            return 'S', ((x, z), (y, z))
        case (('K', x), y):
            return 'K', x
        case ('I', x):
            return 'I', x


def locate(tree, outer):
    # Parent links keep traversal linear even along a long application spine.
    todo = [(tree, None, False)]
    while todo:
        t, trail, leaving = todo.pop()
        if isinstance(t, str):
            continue
        if (outer or leaving) and (r := head(t)):
            path = []
            while trail:
                ch, trail = trail
                path.append(ch)
            return ''.join(reversed(path)), *r
        if not leaving:
            if not outer:
                todo.append((t, trail, True))
            todo.extend(((t[1], ('R', trail), False), (t[0], ('L', trail), False)))


def replace(tree, path, new):
    context = []
    for ch in path:
        left, right = tree
        context.append((ch, right if ch == 'L' else left))
        tree = left if ch == 'L' else right
    for ch, sibling in reversed(context):
        new = (new, sibling) if ch == 'L' else (sibling, new)
    return new


def verify(proof, visit=None):
    keys = {'format','initial','strategy','steps','nodes','moves','final','stop'}
    demand(type(proof) is dict and proof.keys() == keys, 'unexpected certificate fields')
    demand(proof['format'] == 'lantern/1', 'unknown certificate format')
    strategy = proof['strategy']
    demand(strategy in ('normal','applicative'), 'invalid strategy')
    steps, nodes = proof['steps'], proof['nodes']
    demand(type(steps) is int and 0 <= steps <= 2048, 'invalid step budget')
    demand(type(nodes) is int and 1 <= nodes <= 8191, 'invalid node budget')
    initial, moves = proof['initial'], proof['moves']
    demand(type(initial) is str and len(initial) <= nodes, 'invalid initial size')
    demand(type(moves) is list and len(moves) <= steps, 'too many moves')
    tree = decode(initial)
    code = initial
    seen = {code: 0}
    for n in range(len(moves)+1):
        chosen = locate(tree, strategy == 'normal')
        if chosen is None:
            stop = {'kind':'normal-form'}
            break
        if n == steps:
            stop = {'kind':'step-limit'}
            break
        path, rule, new = chosen
        next_tree = replace(tree, path, new)
        after = encode(next_tree)  # at most twice the current tree (one S duplication)
        if len(after) > nodes:
            stop = {'kind':'node-limit', 'required':len(after)}
            break
        demand(n < len(moves), f'missing move {n+1}')
        demand(moves[n] == [path, rule], f'move {n+1} expected {rule} at {path or "root"}')
        tree, code = next_tree, after
        if visit:
            visit(n+1, path, rule, code)
        if code in seen:
            stop = {'kind':'cycle', 'back_to':seen[code]}
            n += 1
            break
        seen[code] = n+1
    demand(n == len(moves), 'moves continue after halt')
    demand(code == proof['final'], 'incorrect final term')
    claimed = proof['stop']
    demand(type(claimed) is dict and claimed.keys() == stop.keys() and
           all(type(claimed[k]) is type(v) and claimed[k] == v for k,v in stop.items()),
           f'incorrect stop, expected {stop}')
    return stop
