"""Finite oracle from the written rehearsal. No imports from the candidate."""
import itertools
import json

BEAT_WINDOWS = {"post": (1, 1), "exact-lead": (-1, -1), "wide-lead": (-2, -1), "late-proof": (1, 1)}


def results(name):
    upper = 3 if name == "late-proof" else 2
    worlds = list(itertools.product(range(1, upper + 1), (2, 3)))
    beat_min, beat_max = BEAT_WINDOWS[name]
    choices = {}
    for proof, go in worlds:
        good = []
        for cut, beat in itertools.product(range(5), repeat=2):
            if cut == go and cut >= proof and beat_min <= beat - cut <= beat_max:
                good.append((cut, beat))
        choices[proof, go] = good

    def valid(plans, see_now):
        common = {}
        for (proof, go), (cut, beat) in zip(worlds, plans):
            for tick in range(5):
                visible_up_to = tick if see_now else tick - 1
                seen = tuple(time if time <= visible_up_to else None for time in (proof, go))
                now = (cut == tick, beat == tick)
                key = (tick, seen)
                if common.setdefault(key, now) != now:
                    return False
        return True

    combos = list(itertools.product(*choices.values()))
    return {
        "counts": [[p, g, len(choices[p, g])] for p, g in worlds],
        "offline_combinations": len(combos),
        "now_strategies_on_reachable_histories": sum(valid(plan, True) for plan in combos),
        "prior_strategies_on_reachable_histories": sum(valid(plan, False) for plan in combos),
    }


if __name__ == "__main__":
    print(json.dumps({name: results(name) for name in BEAT_WINDOWS}, indent=2))
