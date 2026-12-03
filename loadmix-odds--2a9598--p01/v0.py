"""Four-cell integer witness, computed independently of the research engine."""
from fractions import Fraction as F

# Old/new versions, both with 3960 units; each tuple is (failures, units).
old = [(99, 990), (2376, 2970)]
new = [(540, 2970), (880, 990)]

def ratio(x, y):
    return x / (1 - x) / (y / (1 - y))

risks = [[F(x,n) for x,n in arm] for arm in (old,new)]
for i in range(2):
    assert ratio(risks[1][i], risks[0][i]) == 2
standardized = ratio(sum(risks[1])/2, sum(risks[0])/2)
crude = ratio(F(sum(x for x,_ in new),3960), F(sum(x for x,_ in old),3960))
tie = (F(5,8)-risks[1][0])/(risks[1][1]-risks[1][0])
print("Integer witness, old/new load counts", old, new)
print("Conditional 2, 2; balanced OR", standardized, "crude OR", crude, "tie", tie)
assert (standardized, crude, tie) == (F(583,414),F(213,635),F(351,560))
