"""Dimension-two independent matrix experiment. Basis order: 1, e1, e2, e12."""

def apply(matrix, column):
    return tuple(sum(a*b for a, b in zip(row, column)) for row in matrix)


def main():
    vacuum = (1, 0, 0, 0)
    e1 = ((0,-1,0,0), (1,0,0,0), (0,0,0,-1), (0,0,1,0))
    e2 = ((0,0,0,0), (0,0,0,0), (1,0,0,0), (0,-1,0,0))
    cases = [('e1 e1', e1, e1, (-1,0,0,0)), ('e2 e2', e2, e2, (0,0,0,0)),
             ('e1 e2', e1, e2, (0,0,0,1)), ('e2 e1', e2, e1, (0,0,0,-1))]
    for name, left, right, expected in cases:
        got = apply(left, apply(right, vacuum))
        assert got == expected, (name, got, expected)
        print(f'{name}: {got}')
    for column in zip(*((1,0,0,0), (0,1,0,0), (0,0,1,0), (0,0,0,1))):
        assert apply(e2, apply(e2, column)) == (0,0,0,0)
        assert apply(e1, apply(e1, column)) == tuple(-v for v in column)
        assert apply(e1, apply(e2, column)) == tuple(-v for v in apply(e2, apply(e1, column)))
    print('Negative and null squares and anticommutation checked on all four columns.')


if __name__ == '__main__':
    main()
