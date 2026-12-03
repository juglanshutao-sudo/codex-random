"""Small fixed experiment: diagonalization alone is insufficient."""
from math import gcd, lcm
from itertools import product

a, b = 6, 10
assert b % a != 0
print(f"diag(6,10) is diagonal; Smith divisors must be {gcd(a,b)}, {lcm(a,b)}")
for rhs in ([6, 10], [1, 10]):
    hits = [x for x in product(range(-3, 4), repeat=2)
            if [a*x[0], b*x[1]] == rhs]
    print(f"b={rhs}: solutions in [-3,3]^2 = {hits}")
assert 1 % a != 0
print("For b=[1,10], the first original equation proves impossibility: 6*x1=1.")
