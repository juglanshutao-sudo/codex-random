"""V0: an exhaustive check over ordered draws for the four-person example."""
from itertools import product
import json

committees = ["AB", "AD", "BC"]
rows = []
for budget in [1, 2, 3, 4]:
    scores = {}
    for tickets in product(committees, repeat=budget):
        score = min(sum(person in panel for panel in tickets) for person in "ABCD")
        scores[score] = scores.get(score, 0) + 1
    rows.append({"tickets": budget, "ordered_draws": sum(scores.values()),
                 "histogram_minimum_count": scores, "best": max(scores)})
print(json.dumps(rows, indent=2))
