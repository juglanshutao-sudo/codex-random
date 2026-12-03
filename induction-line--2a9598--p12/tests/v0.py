"""Independent finite-game spike. For each prefix find a diagnostic experiment."""
from itertools import product

CARDS = list(product(range(3), repeat=2))
def verdicts(a, b):
    ds, dn = ((y-x) % 3 for x,y in zip(a,b))
    return (ds == 0, ds != 0, dn == 0, dn != 0, ds == 1, ds == 2,
            dn == 1, dn == 2, (ds == 0) != (dn == 0), ds != 0 and dn != 0)

def survivors(pool, a, b, truth):
    return tuple(r for r in pool if verdicts(a,b)[r] == truth)

def play(prefix, pool, target):
    a = prefix
    probes = 0
    while len(pool) > 1:
        def cost(b):
            yes = sum(verdicts(a,b)[r] for r in pool)
            return max(yes,len(pool)-yes)
        b = min(CARDS,key=cost)
        assert cost(b) < len(pool)
        yes = verdicts(a,b)[target]
        pool = survivors(pool,a,b,yes)
        a = b if yes else a
        probes += 1
    return probes

if __name__ == '__main__':
    full = tuple(range(10))
    games = [play(a,full,target) for a in CARDS for target in full]
    print("Initial predecessor × target:",len(games))
    print("Greedy diagnostic trial distribution:", {n:games.count(n) for n in sorted(set(games))})
    print("Worst probes without any opening evidence:",max(games))
    assert max(games) <= 6
    for a, r, s in product(CARDS, full, full):
        if r != s: assert any(verdicts(a,b)[r] != verdicts(a,b)[s] for b in CARDS)
    print("All 45 distinct rule pairs distinguishable at every predecessor.")
