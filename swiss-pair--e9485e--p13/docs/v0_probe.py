"""Find a six-player event where greedy avoidance creates a needless rematch."""
from itertools import combinations


def all_schedules(players):
    if not players:
        yield ()
        return
    first, *others = players
    for partner in others:
        for tail in all_schedules([i for i in others if i != partner]):
            yield ((first, partner),) + tail


def greedy(played):
    rest = list("ABCDEF")
    games = []
    while rest:
        first = rest.pop(0)
        partner = min(rest, key=lambda p: ((first, p) in played, p))
        games.append((first, partner))
        rest.remove(partner)
    return tuple(games)


if __name__ == '__main__':
    schedules = list(all_schedules("ABCDEF"))
    for h1, h2 in combinations(schedules, 2):
        played = set(h1 + h2)
        if len(played) != 6:
            continue
        g = greedy(played)
        alternatives = [s for s in schedules if not played.intersection(s)]
        if played.intersection(g) and alternatives:
            print("Two completed all-draw rounds:", h1, h2)
            print("Greedy:", g, "rematches:", len(played.intersection(g)))
            print("Strict alternatives:", len(alternatives), "of", len(schedules))
            print("One strict schedule:", alternatives[0])
            break
    else:
        raise AssertionError("no counterexample")
