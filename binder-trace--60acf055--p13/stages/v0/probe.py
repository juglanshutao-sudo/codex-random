"""Executable feasibility probe. b=bound, f=free, l=lambda, a=application."""
def shift(t, n, depth=0):
    kind, *args = t
    if kind == 'b':
        return ('b', args[0] + n) if args[0] >= depth else t
    if kind == 'l':
        return ('l', shift(args[0], n, depth + 1))
    if kind == 'a':
        return ('a', *(shift(x, n, depth) for x in args))
    return t


def open_body(t, argument, depth=0):
    kind, *args = t
    if kind == 'b':
        if args[0] == depth:
            return shift(argument, depth)
        return ('b', args[0] - 1) if args[0] > depth else t
    if kind == 'l':
        return ('l', open_body(args[0], argument, depth + 1))
    if kind == 'a':
        return ('a', *(open_body(x, argument, depth) for x in args))
    return t


if __name__ == '__main__':
    body = ('l', ('b', 1))
    for arg, want in [(('f', 'y'), ('l', ('f', 'y'))),
                      (('b', 0), ('l', ('b', 1)))]:
        result = open_body(body, arg)
        assert result == want
        print(body, '<-', arg, '=>', result)
    assert open_body(('b', 1), ('f', 'z')) == ('b', 0)
    print('Removing a binder decrements outward references: PASS')
