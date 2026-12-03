"""V0: independent hand-sized search, including an impossible subset combination."""
import itertools, json
import numpy as np
from press import INKS, PAPER, coat, palette, fit, reductions

def scalar(base, ink):
    return [(1-ink.opacity)*x + ink.opacity*y*(.68+.32*x/255) for x,y in zip(base,ink.rgb)]
def trial(count):
    inks = INKS[:count]
    reverse = inks[::-1]
    desired = np.arange(25).reshape(5,5) % (count + 1)
    image = np.rint(palette(reverse)[desired]).astype('uint8')
    best, order, stops = fit(image, inks)
    oracle = []
    for perm in itertools.permutations(inks):
        sw = [PAPER]
        for ink in perm:
            sw.append(scalar(sw[-1], ink))
        err = sum(min(sum((float(a)-b)**2 for a,b in zip(rgb, v)) for v in sw)
                  for rgb in image.reshape(-1,3))
        oracle.append(err)
    assert abs(best-min(oracle)) < 1e-7 and np.array_equal(stops,desired)
    previous = np.ones(stops.shape, dtype=bool)
    counts = []
    for _, a in reductions(stops,count):
        assert not (a & ~previous).any()
        previous = a
        counts.append(int(a.sum()))
    return dict(inks=count,permutations=len(oracle),order=[i.name for i in order],
                sum_squared_error=round(best,6),independent_minimum=round(min(oracle),6),relief=counts)
def run():
    cases=[trial(n) for n in [2,4]]
    independent=np.array([[coat(PAPER,INKS[0]),coat(PAPER,INKS[1])]])
    constrained,*_ = fit(independent,INKS[:2])
    assert constrained>0.1
    return dict(samples=cases,incompatible_single_coats=dict(independent_blocks_sse=0,
                  reduction_sse=round(constrained,4)))
if __name__=='__main__':
    print(json.dumps(run(), indent=2))
