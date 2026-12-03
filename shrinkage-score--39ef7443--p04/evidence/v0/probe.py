"""One fixed diagonal observation. No dependencies outside Python."""
from math import inf, log
import json

sample = (0.03, 0.5, 1.0, 6.0)
truth = (0.3, 0.8, 1.1, 4.0)
scale = sum(sample) / len(sample)
rows = []
for i in range(21):
    alpha = i / 20
    estimate = [(1-alpha)*x + alpha*scale for x in sample]
    fro = sum((x-y)**2 for x,y in zip(estimate, truth))/sum(y*y for y in truth)
    score = sum(log(x/y)+y/x-1 for x,y in zip(estimate, truth))/(2*len(truth))
    rows.append([alpha, fro, score])
print(json.dumps({"sample":sample,"truth":truth,"grid":rows,
                  "frobenius_best":min(rows,key=lambda r:r[1])[0],
                  "prediction_best":min(rows,key=lambda r:r[2])[0]},indent=2))
