"""Small independently enumerable V0 acceptance fixture."""
import itertools
import json


def compare():
    capacities = (80, 50)
    jobs = (50, 40, 40)
    left = list(capacities)
    greedy = []
    for weight in jobs:
        choice = next((i for i, value in enumerate(left) if value >= weight), None)
        greedy.append(choice)
        if choice is not None:
            left[choice] -= weight
    full = []
    for choice in itertools.product(range(len(capacities)), repeat=len(jobs)):
        used = [sum(w for w, k in zip(jobs, choice) if k == i) for i in range(2)]
        if all(u <= c for u, c in zip(used, capacities)):
            full.append(choice)
    assert greedy == [0, 1, None] and full == [(1, 0, 0)]
    return dict(capacities_g=capacities, jobs_g=jobs, first_fit=greedy, full_assignments=full)


if __name__ == '__main__':
    print(json.dumps(compare(), indent=2))
