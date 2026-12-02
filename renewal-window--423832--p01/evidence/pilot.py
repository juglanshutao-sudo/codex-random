from fractions import Fraction as F

lengths = [2, 5, 14]
probabilities = [F(1,2), F(1,4), F(1,4)]
W = 10
weights = [p * max(0, W - d + 1) for d, p in zip(lengths, probabilities)]
visible = [(d,p) for d,p in zip(lengths, probabilities) if d <= W]
print("population", sum(d*p for d,p in zip(lengths,probabilities)))
print("complete target", sum(d*w for d,w in zip(lengths,weights))/sum(weights))
print("corrected target",sum(d*p for d,p in visible)/sum(p for d,p in visible))
