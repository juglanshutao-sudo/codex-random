from itertools import product
from mechanism import Rig

worst = 0
count = 0
for b, c, gear in product((1.02, 1.12, 1.5), (.6, 1.12, 1.5), (.45, .69, .9)):
    rig = Rig(1, b, c, gear)
    previous = -1
    for i in range(1001):
        state = rig.pose(i/1000)
        ideal = (1, b, c)*2
        worst = max(worst, *(abs(a-z) for a, z in zip(state.lengths(), ideal)))
        assert state.tip[0] > previous
        previous = state.tip[0]
        count += 1
assert worst < 1e-12
print(f"{count} poses, 6 fixed-length links, strictly increasing half-span, largest length error {worst:.3e} inner-rib units.")
