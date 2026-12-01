"""Small direct cut-set enumeration. No production solver dependencies."""
import itertools
import json

def solve(y, cap):
    levels = (0, 2, 5)
    best = (float("inf"), (), ())
    for mask in itertools.product((False, True), repeat=len(y)-1):
        cuts = tuple(i+1 for i, add in enumerate(mask) if add)
        bounds = (0,) + cuts + (len(y),)
        score = 2.7 * len(cuts)
        fit = []
        for a,b in zip(bounds, bounds[1:]):
            loss,level = min(
                (sum(min((v-l)**2, cap) for v in y[a:b]), l)
                for l in levels
            )
            score += loss
            fit.append(level)
        best = min(best, (score, cuts, tuple(fit)))
    return {"objective": round(best[0], 4), "cuts": best[1], "levels": best[2]}

if __name__ == "__main__":
    trials = []
    for duration in (0,1,2,3):
        samples = [0]*8 + [2]*5
        samples[2:2+duration] = [5]*duration
        trials.append({"duration":duration, "samples":samples,
                       "squared":solve(samples, float("inf")),
                       "capped":solve(samples,2.25)})
    print(json.dumps(trials, indent=2))
