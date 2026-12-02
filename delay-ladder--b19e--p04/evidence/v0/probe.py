"""Small feasibility probe. Times are in RC units for R1=R2 and C1=C2."""
import json
import math


def step(t):
    slow = (3 - math.sqrt(5)) / 2
    fast = (3 + math.sqrt(5)) / 2
    return 1 - (fast * math.exp(-slow*t) - slow * math.exp(-fast*t)) / (fast - slow)


def bisect(f, low, high):
    for _ in range(60):
        mid = (low + high)/2
        if f(mid) < 0.5:
            low = mid
        else:
            high = mid
    return (low + high)/2


median = bisect(step, 0.0, 10.0)
# Backward Euler with independently assembled 2x2 nodal equations.
dt = 0.001
left = right = 0.0
n = 0
while right < 0.5:
    old_right = right
    b1, b2 = left + dt, right
    det = (1 + 2*dt)*(1 + dt) - dt**2
    left = ((1+dt)*b1 + dt*b2) / det
    right = (dt*b1 + (1+2*dt)*b2) / det
    n += 1
cross = dt * (n - 1 + (0.5 - old_right)/(right - old_right))
output = dict(exact_t50_RC=median, elmore_RC=3, single_pole_RC=math.log(2)*3,
              backward_euler_t50_RC=cross, dt_RC=dt, agrees_within_0p1_percent=abs(cross/median-1)<0.001)
print(json.dumps(output, indent=2))
assert output['agrees_within_0p1_percent']
