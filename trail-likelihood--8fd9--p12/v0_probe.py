"""Two parallel trails joined outside the observed window. Fit and classify whole walks."""
import json
import random
import statistics


def probe():
    randomizer = random.Random(203)
    # Known training labels give the signed errors on each parallel path.
    training = [randomizer.gauss(0, 5) for _ in range(300)]
    sigma = (statistics.mean(x*x for x in training))**.5
    nearest = coherent = 0
    for _ in range(30):
        trail = randomizer.choice((0, 10))
        ys = [trail+randomizer.gauss(0, 5) for _ in range(15)]
        nearest += sum(min((0,10), key=lambda e:abs(y-e))==trail for y in ys)
        costs = [sum((y-e)**2/(2*sigma**2) for y in ys) for e in (0,10)]
        coherent += len(ys) * ((0,10)[costs.index(min(costs))]==trail)
    return {'seed':203, 'train_residuals':300, 'fitted_sigma_m':sigma, 'test_traces':30,
            'test_points':450, 'nearest_correct':nearest, 'whole_trace_correct':coherent,
            'criterion':'gain > 5 percentage points', 'pass':(coherent-nearest)/450>.05}


if __name__=='__main__':
    print(json.dumps(probe(), indent=2))
