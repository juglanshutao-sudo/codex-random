"""Find a minimum number of grouping pairs by inverse Pratt parsing."""
from functools import cache


def minimum(g, tree):
    """Return a canonical minimum-pair spelling and count solved DP states.

    floor: threshold of the enclosing expression loop.
    follow: precedence of the first infix after this tree (-1 for EOF or ')').
    The enclosing loop may consume follow; all deeper calls must stop before it.
    """
    @cache
    def solve(t, floor, follow):
        if isinstance(t, str):
            return 0, False

        op = t[0]
        bare = float('inf')
        if len(t) == 2:
            threshold = g.prefix[op]
            if follow < threshold:
                bare = solve(t[1], threshold, follow)[0]
        else:
            power, threshold = g.infix[op]
            if floor <= power and follow < threshold:
                bare = solve(t[1], floor, power)[0] + solve(t[2], threshold, follow)[0]

        # A group starts a fresh Pratt expression and shields its right edge.
        if (floor, follow) != (0, -1):
            grouped = 1 + solve(t, 0, -1)[0]
            if grouped < bare:
                return grouped, True
        return bare, False

    def spell(t, floor, follow):
        if isinstance(t, str):
            return t
        _, grouped = solve(t, floor, follow)
        if grouped:
            return '(' + spell(t, 0, -1) + ')'
        op = t[0]
        if len(t) == 2:
            return op + ' ' + spell(t[1], g.prefix[op], follow)
        power, threshold = g.infix[op]
        left = spell(t[1], floor, power)
        right = spell(t[2], threshold, follow)
        return f'{left} {op} {right}'

    try:
        cost = solve(tree, 0, -1)[0]
        text = spell(tree, 0, -1)
        assert text.count('(') == cost
        return text, solve.cache_info().misses
    finally:
        solve.cache_clear()
