"""V0: a grain repeatedly crosses the end of a tiny ramp source."""
import math

ramp = [i / 31 * 2 - 1 for i in range(32)]
wrap = [ramp[i % len(ramp)] for i in range(256)]
fold = [ramp[31 - abs(i % 62 - 31)] for i in range(256)]
window = [0.5 - 0.5 * math.cos(math.tau * i / 255) for i in range(256)]
max_step = lambda x: max(abs(a-b) for a, b in zip(x, x[1:]))
for name, values in (("wrap", wrap), ("reflect", fold)):
    tapered = [a*b for a,b in zip(values,window)]
    print(f"{name}: unwindowed max step {max_step(values):.6f}, Hann max step {max_step(tapered):.6f}, endpoints {tapered[0]:.1f},{tapered[-1]:.1f}")
assert max_step(fold) < 0.07
assert max_step(wrap) == 2
assert window[0] == window[-1] == 0
