"""V0 two-night paper-mechanism probe; independent of the six-night edition."""
from itertools import product


def run(dice, reserve, orders, decisions):
    wick, earned, delivered = 0, 0, set()
    for pair, (step, order) in zip(dice, decisions):
        assert step in pair
        wick += step
        reserve += sum(pair) - step
        if order:
            low, high, cost, receipt = orders[order]
            assert order not in delivered and low <= wick <= high and reserve >= cost
            reserve -= cost
            earned += receipt
            delivered.add(order)
        reserve = max(0, reserve - 1)
    return wick, reserve, earned - 2 * (len(orders) - len(delivered))


def enumerate_paths(dice, reserve, orders):
    for path in product(*[tuple(product(sorted(set(pair)), ['', *orders])) for pair in dice]):
        try:
            yield path, run(dice, reserve, orders, path)
        except AssertionError:
            continue


if __name__ == '__main__':
    dice = [(2, 5), (3, 3)]
    for name, orders in [('late', {'A': (5, 5, 3, 3), 'B': (8, 8, 3, 8)}),
                         ('early', {'A': (2, 2, 4, 3), 'B': (5, 5, 4, 8)})]:
        print(name, 'start wax 2, dice', dice)
        legal = list(enumerate_paths(dice, 2, orders))
        for step in [2, 5]:
            score, path, end = max((end[-1], path, end) for path, end in legal if path[0][0] == step)
            print('  first wick', step, 'best decisions', path, 'endpoint (wick,wax,net)', end)
    print('Counterfactual proof uses both dice pairs in advance.')
