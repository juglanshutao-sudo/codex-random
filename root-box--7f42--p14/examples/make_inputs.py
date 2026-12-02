"""Build original test families and encode a published system from its equations."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def system(variables, equations, seeds):
    return {'schema': 'rootbox.system.v1', 'variables': list(variables),
            'equations': equations,
            'candidates': [{'label': label, 'point': list(point)} for label, point in seeds]}


def close_pair(k):
    # Distinct exact roots ±2^-k of x²=2^-2k, y=x. Start 10% away.
    d = 2**k
    return system('xy', [[[1, 2, 0], [f'-1/{d*d}', 0, 0]], [[1, 0, 1], [-1, 1, 0]]],
                  [(name, [f'{i*11}/{10*d}']*2) for name, i in [('left', -1), ('right', 1)]])


def mixed(k):
    # Determinant-one row transformation; roots fixed while coefficient scale changes.
    m = 2**k
    return system('xy', [[[1, 2, 0], [v, 0, 2], [-2-3*v, 0, 0]] for v in [m, m+1]],
                  [('positive', ['1.4142', '1.7321'])])


def transformed():
    # u=x+y-1, v=x-y+1. All four sign choices of u=±√2, v=±√3.
    a = [[1,2,0], [2,1,1], [1,0,2], [-2,1,0], [-2,0,1], [-1,0,0]]
    b = [[1,2,0], [-2,1,1], [1,0,2], [2,1,0], [-2,0,1], [-2,0,0]]
    return system('xy', [a,b], [('++', ['1.57','0.84']),
                                ('+-', ['-0.16','2.57']), ('-+', ['0.16','-0.57']),
                                ('--', ['-1.57','1.16'])])


def published():
    # Expanded independently from the factored equation in the HC.jl certification guide.
    f = [[1,6,0],[1,4,2],[-2,4,0],[1,2,4],[1,0,6],[-2,0,4],
         [-1,2,0],[-1,0,2],[2,0,0],[1,5,1]]
    g = [[1,2,0],[2,1,2],[-2,0,2],['-1/2',0,0]]
    return system('xy', [f,g], [('A',['-1.6714214','0.6552052']),
                                 ('B',['-0.936898','0.3122841']),
                                 ('C',['0.8209789','-0.6971326']),
                                 ('D',['0.8999179','-1.2441828'])])


def write(name, data):
    (HERE / (name + '.json')).write_text(json.dumps(data, indent=2) + '\n')


if __name__ == '__main__':
    write('published', published())
    write('translated', transformed())
    write('near-pair', close_pair(25))
    write('singular', system('xy', [[[1,2,0]], [[1,0,1]]],
                             [('exact', [0,0]), ('offset', ['0.001',0])]))
    write('overlap', system('xyz', [[[1,1,0,0]], [[1,0,1,0]], [[1,0,0,1]]],
                            [('first',[0,0,0]), ('second',['0.01',0,0])]))
    write('mixed', mixed(30))
