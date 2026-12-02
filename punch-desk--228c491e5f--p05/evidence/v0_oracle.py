"""Small-card exhaustive oracle independent of the production alignment."""
from itertools import combinations


def enumerate_best(route, card):
    for size in range(min(len(route), len(card)), -1, -1):
        choices = []
        for course_indices in combinations(range(len(route)), size):
            expected = tuple(route[i] for i in course_indices)
            for card_indices in combinations(range(len(card)), size):
                if expected == tuple(card[i] for i in card_indices):
                    choices.append(tuple(zip(course_indices, card_indices)))
        if choices:
            return choices


if __name__ == "__main__":
    cases = [
        ("IOF butterfly", "31 33 31 32 31", "31 32 31 33 31"),
        ("stray control", "31 45 32", "31 65 45 32"),
        ("same station twice", "31 31", "31"),
    ]
    for title, route, card in cases:
        answers = enumerate_best(route.split(), card.split())
        first = [(i+1, j+1) for i, j in answers[0]]
        print(f"{title} | matched={len(first)} | alternatives={len(answers)} | course/raw={first}")
    times = [0, 90, None, 260, 300]
    legs = [b-a if a is not None and b is not None else None for a, b in zip(times, times[1:])]
    assert legs == [90, None, None, 40]
    print(f"confirmed untimed control | legs={legs} | elapsed={times[-1]-times[0]}")
