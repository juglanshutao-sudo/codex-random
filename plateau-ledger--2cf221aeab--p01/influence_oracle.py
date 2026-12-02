"""Independent, exhaustive contiguous-partition least-squares oracle (small n)."""
from fractions import Fraction
from itertools import product


def fit(values,weights):
    best = None
    for cuts in product((False,True),repeat=len(values)-1):
        bounds = [0] + [i+1 for i,cut in enumerate(cuts) if cut] + [len(values)]
        predictions = []
        for a,b in zip(bounds,bounds[1:]):
            weight = sum(weights[a:b])
            total = sum(y*w for y,w in zip(values[a:b],weights[a:b]))
            mean = Fraction(total,weight)
            predictions.extend([mean]*(b-a))
        if any(a>b for a,b in zip(predictions,predictions[1:])):
            continue
        loss = sum(w*(y-p)**2 for y,w,p in zip(values,weights,predictions))
        if best is None or loss < best[0]:
            best = loss,predictions
    return best[1]
