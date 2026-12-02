"""Small independent one-rung spike. Tracks A/B as distinct travellers."""
from itertools import permutations


def release(queue):
    source = 0
    exit_by_name = {}
    for name, enter in queue:
        if enter == source:
            source = 1 - source
            enter = source
        exit_by_name[name] = enter
    return exit_by_name, source


if __name__ == "__main__":
    pair = [('Ada', 0), ('Kit', 1)]
    answers = [release(order) for order in permutations(pair)]
    assert answers == [({'Ada': 1, 'Kit': 0}, 0), ({'Kit': 1, 'Ada': 1}, 1)]
    assert release([('Kit', 1)]) == ({'Kit': 1}, 0)
    for queue, outcome in zip(permutations(pair), answers):
        print(queue, '=>', outcome)
