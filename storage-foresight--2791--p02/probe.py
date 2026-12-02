"""V0. Exhaustively score two-day schedules, independently of the V1 simulator."""
from itertools import product


def fork(future):
    winners = {}
    for a, b in product(range(3), repeat=2):
        storage = 3
        shortage = spill = turbine = 0
        for inflow, demand, release in ((0, 1, a), (future, 2, b)):
            available = storage + inflow
            served = min(available, demand)
            available -= served
            if release > available:
                break
            storage = min(3, available - release)
            shortage += demand - served
            spill += available - release - storage
            turbine += release
        else:
            score = 0.694875 * turbine - 3 * shortage - 0.25 * spill - 0.5 * max(0, 1 - storage)
            if a not in winners or winners[a][0] < score:
                winners[a] = (score, shortage, spill, turbine, storage)
    return winners


if __name__ == "__main__":
    print("next_inflow,first_release,score,shortage,spill,turbine,final_storage")
    for future in (0, 6):
        for release, (score, *volumes) in fork(future).items():
            print(future, release, f"{score:.6f}", *volumes, sep=",")
