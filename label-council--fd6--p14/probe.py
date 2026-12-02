"""V0: recover from one annotator's systematic cyclic confusion, with anchors."""
from math import prod

labels = range(3)
anchors = [(truth, (truth, (truth + 1) % 3)) for truth in labels for _ in range(5)]
votes = (2, 0)
scores = []
for truth in labels:
    examples = [observed for gold, observed in anchors if gold == truth]
    scores.append(prod((1 + sum(row[w] == vote for row in examples)) /
                       (len(examples) + 3) for w, vote in enumerate(votes)) / 3)
posterior = [p / sum(scores) for p in scores]
assert max(range(3), key=posterior.__getitem__) == 2
assert abs(posterior[2] - 36 / 38) < 1e-12
print("15 calibration items; votes (2, 0); posterior", *[round(p, 7) for p in posterior])
