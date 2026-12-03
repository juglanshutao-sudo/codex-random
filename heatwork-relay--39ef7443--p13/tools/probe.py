"""Deterministically find witnesses from positive traces with windows loosened around them."""
import json
from random import Random
from oracle import initial, moves, analyze


def sample(n, seed):
    rng = Random(seed)
    board = [(i, 0) for i in range(3)]
    rules = [None] * n
    front = 3
    beat = 0
    while any(board):
        beat += 1
        k = rng.randrange(2)
        board[k], board[k+1] = board[k+1], board[k]
        board = [(x[0], x[1] + 3 - i) if x else None for i, x in enumerate(board)]
        if beat == 1 and n > 3 and rng.random() < .35:
            continue
        if rng.random() < .15 and beat < n:
            continue
        weights = [x[1] + 2 if x else 0 for x in board]
        j = rng.choices(range(3), weights=weights)[0]
        i, dose = board[j]
        rules[i] = (max(1, dose-rng.randrange(3)), dose+rng.randrange(1,4), beat+rng.randrange(1,3))
        board[j] = (front, 0) if front < n else None
        front = min(front+1, n)
    return rules


def inspect(rules):
    home = initial(rules)
    solve = analyze(rules)
    solution = solve(home)
    if solution is None:
        return None
    trap = None
    state = home
    for index, action in enumerate(solution):
        options = dict(moves(rules, state))
        for (k, sold), successor in options.items():
            if sold is not None and solve(successor) is None and (k, None) in options:
                deferred = solve(options[k, None])
                if deferred is not None:
                    trap = dict(prefix=solution[:index], swap=k, tempting=sold, defer_tail=deferred)
                    break
        state = options[action]
        if trap:
            break
    winning_first = sorted({action[0] for action, child in moves(rules, home) if solve(child) is not None})
    return dict(solution=solution, greedy_trap=trap, winning_first=winning_first,
                states_evaluated=solve.cache_info().currsize)


def main():
    found = []
    for n in range(3,7):
        for seed in range(2500):
            rules = sample(n, seed)
            res = inspect(rules)
            if not res:
                continue
            length = len(res["solution"])
            if n == 3 and (length != 3 or len(res["winning_first"]) != 2):
                continue
            if n == 4 and (length < 5 or len(res["winning_first"]) != 1):
                continue
            if n == 5 and (length < 6 or not res["greedy_trap"]):
                continue
            if n == 6 and (length < 8 or len(res["winning_first"]) != 1):
                continue
            found.append(dict(count=n, seed=seed, rules=rules, **res))
            break
        else:
            raise RuntimeError(f"no match for {n}")
    print(json.dumps(found, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
