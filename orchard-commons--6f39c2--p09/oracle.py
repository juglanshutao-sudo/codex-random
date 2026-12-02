"""Independent exact-cover oracle; puzzle cells are row-major, zero based."""
import argparse
import itertools
import json
import random


def neighbours(cell, width, height):
    x, y = cell % width, cell // width
    for dx, dy in [(1, 0), (0, 1), (-1, 0), (0, -1)]:
        a, b = x + dx, y + dy
        if 0 <= a < width and 0 <= b < height:
            yield b * width + a


def shapes(p, start):
    width, height = p['w'], p['h']
    region_set = {frozenset([start])}
    forbidden = set(p['wells']) - {start}
    for _ in range(1, p['quota']):
        region_set = {region | {n} for region in region_set for c in region
                      for n in neighbours(c, width, height) if n not in region and n not in forbidden}
    flowers = set(p['flowers'])
    return sorted(tuple(sorted(group)) for group in region_set if len(group & flowers) == 1)


def solve(p, limit=2):
    choices = [shapes(p, a) for a in p['wells']]
    solutions = []
    visits = 0

    def visit(left, used, answer):
        nonlocal visits
        visits += 1
        if len(solutions) >= limit:
            return
        if not left:
            if len(used) == p['w'] * p['h']:
                solutions.append(dict(answer))
            return
        options = [(i, [g for g in choices[i] if not used.intersection(g)]) for i in left]
        i, candidates = min(options, key=lambda t: len(t[1]))
        for group in candidates:
            visit(left - {i}, used.union(group), answer + [(i, group)])
            if len(solutions) >= limit:
                break

    visit(set(range(len(choices))), set(), [])
    return choices, solutions, visits


def generate(seed):
    rng = random.Random(seed)
    result = []
    for width, height, threshold in [(4, 3, 3), (4, 4, 10), (5, 4, 16), (6, 4, 26)]:
        n = width * height
        for attempt in itertools.count(1):
            if attempt > 10000:
                raise RuntimeError('search budget exceeded')
            picks = rng.sample(range(n), n // 2)
            p = dict(w=width, h=height, quota=4, wells=sorted(picks[:n//4]), flowers=sorted(picks[n//4:]))
            choices, solutions, visits = solve(p)
            if len(solutions) == 1 and min(map(len, choices)) > 0 and visits >= threshold:
                result.append(dict(puzzle=p, draws=attempt, search_nodes=visits,
                                   region_candidates=list(map(len, choices)), solution=solutions[0]))
                break
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=816)
    args = parser.parse_args()
    print(json.dumps(generate(args.seed), indent=2))
