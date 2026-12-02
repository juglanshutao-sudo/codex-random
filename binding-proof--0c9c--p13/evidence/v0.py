"""V0 binding-power experiment. One-character alphabet, no general I/O."""
import ast

def probe(source):
    tokens = iter(source + '$')
    token = next(tokens)
    def expr(minimum):
        nonlocal token
        first, token = token, next(tokens)
        lhs = ('~', expr(1)) if first == '~' else first
        while token in '+^' and 1 >= minimum:
            op, token = token, next(tokens)
            lhs = (op, lhs, expr(2 if op == '+' else 1))
        return lhs
    return expr(0)

expected = {
    'a^b+c': ('^', 'a', ('+', 'b', 'c')),
    'a+b^c': ('^', ('+', 'a', 'b'), 'c'),
    'a+~b+c': ('+', 'a', ('~', ('+', 'b', 'c'))),
}
for source, tree in expected.items():
    assert probe(source) == tree
    print(source, '=>', tree)
for source in ('-a**b', 'a**-b', '(-a)**b'):
    print(source, '=>', ast.dump(ast.parse(source, mode='eval').body))
