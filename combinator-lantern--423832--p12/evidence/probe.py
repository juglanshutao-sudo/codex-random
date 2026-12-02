"""V0 experiment: does the standard self-application produce a short exact cycle?"""
D = (('S', 'I'), 'I')
seed = (('K', 'a'), (D, D))


def next_term(t, outer):
    def root():
        match t:
            case ((('S', x), y), z):
                return ((x, z), (y, z))
            case (('K', x), _):
                return x
            case ('I', x):
                return x
    if isinstance(t, tuple):
        if outer and (r := root()) is not None:
            return r
        l, r = t
        if (v := next_term(l, outer)) is not None:
            return v, r
        if (v := next_term(r, outer)) is not None:
            return l, v
        return root()


for outer in [True, False]:
    t, visited = seed, {seed: 0}
    for n in range(1, 21):
        t = next_term(t, outer)
        assert t is not None
        if t == 'a' or t in visited:
            print('outermost' if outer else 'innermost', 'step', n,
                  'result', 'a' if t == 'a' else 'repeat of step ' + str(visited[t]))
            assert (outer and n == 1 and t == 'a') or (not outer and t == seed and n == 3)
            break
        visited[t] = n
    else:
        raise AssertionError('no witness in 20 steps')
