"""Manual state oracle, inverse-response oracle, and deterministic replay."""
from dataclasses import replace
from math import log
from staircase import Design, Likelihood, TARGET, reversal_estimate, simulate

d = Design(low=0, high=2, start=1, step=1, threshold=1, trials=10)
rows = simulate(d, 0, [int(c) for c in "1111000110"])
assert [r.level for r in rows] == [1,1,0,0,0,1,2,2,2,1]
assert [r.trial for r in rows if r.blocked] == [4,7]
assert [r.trial for r in rows if r.reversal] == [5,9]
assert rows[-1].command == 1 and rows[-1].next_level is None
assert reversal_estimate(rows, 2) == (2, None)
print("manual 1111000110: levels", [r.level for r in rows], "blocked [4,7], turns [5,9], unavailable after discarding two")
p = TARGET
assert abs(p*p - ((1-p) + p*(1-p))) < 1e-14
for responses, expected in [([0], 1), ([1,0], 1), ([1,1], -1)]:
    actual = simulate(replace(d, trials=len(responses)), 7, responses)
    assert actual[-1].command == expected
assert abs(d.probability(d.threshold) - p) < 1e-14
print(f"three cycle paths and balance checked: P(down)={p*p:.8f} P(up)={(1-p)+p*(1-p):.8f} p(theta)={d.probability(d.threshold):.8f}")
d = Design(trials=100)
rows = [replace(r, level=4.0, correct=int(r.trial<=75)) for r in simulate(d, 7)]
fit = Likelihood(d, d.slope)
value, status, _ = fit.fit(rows)
exact = 4 - (log((.75-d.guess)/(1-d.lapse-.75)) - d.offset)/d.slope
assert abs(value-exact) <= (d.high-d.low)/1600 + 1e-10 and status == "interior"
for answer, side in [(1,"lower"), (0,"upper")]:
    _, status, _ = fit.fit([replace(r,correct=answer) for r in rows])
    assert status == side
print(f"fixed x=4, 75/100 correct: analytic theta {exact:.6f}, grid {value:.6f}; all-correct lower, all-error upper")
assert simulate(d, 20261202) == simulate(d, 20261202)
print("same-seed equality for all fields of 100 presentations")
