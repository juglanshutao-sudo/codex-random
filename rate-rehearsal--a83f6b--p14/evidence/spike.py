"""Two-actor laboratory calculation. Run from the project root."""
from fractions import Fraction
import json


def experiment(credits, refund):
    # Sample queue constrains Frame / Pack to 2/3.
    ratio = Fraction(2, 3)
    if ratio != Fraction(2, refund):
        return {"status": "inconsistent", "ratios": [str(ratio), str(Fraction(2, refund))]}
    samples = 0
    left = [ratio.denominator, ratio.numerator]
    markings = [[samples, credits]]
    schedule = []
    while any(left):
        if left[0] and credits >= 2:
            samples += 2
            credits -= 2
            left[0] -= 1
            schedule.append("Pack")
        elif left[1] and samples >= 3:
            credits += refund
            samples -= 3
            left[1] -= 1
            schedule.append("Frame")
        else:
            break
        markings.append([samples, credits])
    return {"status": "blocked" if any(left) else "periodic", "schedule": schedule,
            "markings": markings, "remaining": left}


if __name__ == "__main__":
    runs = [experiment(4, 3), experiment(3, 3), experiment(4, 2)]
    assert runs[0]["markings"] == [[0, 4], [2, 2], [4, 0], [1, 3], [3, 1], [0, 4]]
    assert runs[1]["markings"] == [[0, 3], [2, 1]]
    assert runs[2]["ratios"] == ["2/3", "1"]
    print(json.dumps(runs, indent=2))
