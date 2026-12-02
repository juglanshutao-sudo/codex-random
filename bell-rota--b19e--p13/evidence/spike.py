"""An independent four-attack experiment with two hands and exactly one copy per bell."""
from itertools import product


def accepted(gap):
    # Both hands are busy until 600 ms. B rings again when C must be acquired.
    score = [(0, 600, "A"), (0, 600, "B"), (600 + gap, 900, "C"), (600 + gap, 900, "B")]
    answers = []
    for fingering in product("LR", repeat=4):
        previous = {}
        legal = True
        for (on, off, bell), hand in zip(score, fingering):
            if hand in previous:
                end, last = previous[hand]
                if end + (200 if last != bell else 0) > on:
                    legal = False
                    break
            previous[hand] = off, bell
        if legal:
            answers.append("".join(fingering))
    return answers


if __name__ == "__main__":
    for gap, want in [(199, []), (200, ["LRLR", "LRRL", "RLLR", "RLRL"])]:
        plans = accepted(gap)
        print(f"gap={gap}ms trials=16 feasible={len(plans)} assignments={plans}")
        assert plans == want
