"""Prototype: count conditional top-two hits by inspecting all 120 schedules."""
from itertools import permutations
from fractions import Fraction
from math import comb

n, k = 5, 2
population = list(permutations(range(1, n+1)))
next_value = Fraction(0)
for t in range(n, 0, -1):
    rewards = []
    for r in range(1, t+1):
        cases = [p for p in population if sorted(p[:t]).index(p[t-1])+1 == r]
        hits = sum(p[t-1] <= k for p in cases)
        count = sum(comb(k, h)*comb(n-k, t-h) for h in range(r, min(t,k)+1) if t-h <= n-k)
        reward = Fraction(count, comb(n,t))
        assert reward == Fraction(hits, len(cases))
        rewards.append(reward)
        print(f't={t} r={r} hits={hits}/{len(cases)} reward={reward} next={next_value if t<n else "forced"}')
    next_value = sum(max(reward, next_value) for reward in rewards)/t
print('N=5 k=2 optimal',next_value)
