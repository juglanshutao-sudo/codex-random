"""Check all two-digit Bernoulli intervals for small rationals, including ties."""
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

from certify import ascending
from sampler import CountedRandom, Sampler, prefix_bernoulli, prefix_threshold


class Digits:
    def __init__(self, digits):
        self.digits = iter(digits)

    def getrandbits(self, width):
        assert width == 4
        return next(self.digits)


def check():
    intervals = 0
    for den in range(1, 65):
        for num in range(den + 1):
            threshold = prefix_threshold(num, den)
            for i in range(256):
                digits = Digits(divmod(i, 16))
                try:
                    actual = prefix_bernoulli(digits, threshold)
                except StopIteration:
                    actual = None
                # The two digits specify a uniform interval [i/256, (i+1)/256).
                expected = (True if (i + 1) * den <= num * 256
                            else False if i * den >= num * 256 else None)
                assert actual is expected, (num, den, i)
                intervals += 1
    for final_digit in (4, 6):
        digits = Digits([5]*12 + [final_digit])
        assert prefix_bernoulli(digits, prefix_threshold(1, 3)) is (final_digit == 4)
    trials = []
    for method,k in (("whole",0), ("window",0), ("window",2), ("window",6), ("dp",6)):
        engine = Sampler(6, k, Fraction(2,3), method, "exact-prefix")
        result = engine.draw(CountedRandom(45), 2500)
        seen = Counter(map(tuple,result["samples"]))
        assert set(seen) == set(ascending(6))
        target = 2500 / len(seen)
        chi = sum((count-target)**2/target for count in seen.values())
        assert chi < 42
        trials.append({"method":method,"k":k,"chi_square_df10":chi})
    path = Path(__file__).resolve().parent / "samples/prefix.json"
    saved = json.loads(path.read_text())
    a = saved["input"]
    rng = CountedRandom(a["seed"])
    engine = Sampler(a["n"],a["k"],Fraction(a["q"]),a["method"],a["mode"])
    actual = engine.draw(rng,a["batch"],a["limit"],a["trace"])
    assert actual == {key:saved[key] for key in actual} and rng.bits == saved["requested_bits"]
    assert Sampler(0,0,Fraction(1,2),"window","exact-prefix").draw(CountedRandom(0),1)["samples"] == [[]]
    return {"two_digit_interval_checks":intervals,"deep_tie_cases":2,"prefix_sample_replay":True,
            "empty_case":True,"diagnostics":trials}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
