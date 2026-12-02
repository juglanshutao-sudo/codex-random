"""Transport one marked AST node through the context and the surviving arguments."""
from ski import bounds, display

# Prefix before contraction -> prefix(es) after contraction. Rule skeleton and
# erased arguments have no descendant. Newly created applications get no mark.
ARGUMENTS = {
    'I': [('R', ('',))],
    'K': [('LR', ('',))],
    'S': [('LLR', ('LL',)), ('LR', ('RL',)), ('R', ('LR', 'RR'))],
}


class Witness:
    def __init__(self, term, origin):
        path = '' if origin == 'root' else origin
        if any(ch not in 'LR' for ch in path):
            raise ValueError('watch path must contain only L/R, or use root')
        end = bounds(term)
        i = 0
        for depth, ch in enumerate(path):
            if term[i] != '.':
                raise ValueError(f'watch path leaves the tree at {path[:depth] or "root"}')
            i = i+1 if ch == 'L' else end[i+1]
        self.paths = [path]
        self.original = display(term[i:end[i]])

    def advance(self, redex, rule):
        next_paths = []
        for path in self.paths:
            if not path.startswith(redex):
                next_paths.append(path)
                continue
            relative = path[len(redex):]
            for old, destinations in ARGUMENTS[rule]:
                if relative.startswith(old):
                    tail = relative[len(old):]
                    next_paths.extend(redex + dest + tail for dest in destinations)
                    break
        self.paths = sorted(next_paths)

    def describe(self):
        count = len(self.paths)
        if count == 0:
            return 'watch · no surviving occurrence'
        shown = ', '.join(path or 'root' for path in self.paths[:8])
        if count > 8:
            shown += f', … ({count} total)'
        return f'watch · {shown}'
