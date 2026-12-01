"""V0: exhaust the words needed to distinguish two partial protocol recognizers."""
from itertools import product

machines = [
    ({('ready', 'open'): 'holding', ('holding', 'close'): 'done'}, {'done'}),
    ({('ready', 'open'): 'holding', ('holding', 'close'): 'holding'}, {'done'}),
]


def accepts(machine, word):
    table, finals = machine
    state = 'ready'
    for token in word:
        state = table.get((state, token))
    return state in finals


for size in range(4):
    witnesses = [word for word in product(('close', 'open'), repeat=size)
                 if accepts(machines[0], word) != accepts(machines[1], word)]
    print(f'length={size} differing words={witnesses}')
    if witnesses:
        assert size == 2 and witnesses == [('open', 'close')]
        break
else:
    raise AssertionError('expected distinguishing word absent')
