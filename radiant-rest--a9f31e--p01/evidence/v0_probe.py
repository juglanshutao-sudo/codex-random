"""Independent V0: integrate the dimensional energy balance to a cooling event."""
from math import log
from scipy.integrate import solve_ivp

a, eps, capacity, area, sigma = 300.0, 0.8, 900.0, 0.12, 5.670374419e-8
scale = capacity / (eps * area * sigma)
print("initial_K,target_K,event_s,ambient_error_pct,initial_error_pct")
for start, target in [(306, 303), (600, 450), (600, 303)]:
    def reached(_, t):
        return t[0] - target

    reached.terminal = True
    event = solve_ivp(lambda _, t: -(t**4-a**4)/scale, (0, 1e6), [float(start)],
                      events=reached, rtol=1e-11, atol=1e-12).t_events[0][0]
    factor = scale * log((start-a)/(target-a))
    times = [factor/(4*a**3), factor/((start+a)*(start**2+a**2))]
    print(f"{start},{target},{event:.9f}," + ",".join(f"{100*(t/event-1):.8f}" for t in times))
