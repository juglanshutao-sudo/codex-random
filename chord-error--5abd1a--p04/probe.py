"""V0: a zero chord can enclose a nonzero curve."""
p = [0j, 1+3j, -1+3j, 0j]
midpoint = (p[0] + 3*p[1] + 3*p[2] + p[3]) / 8
assert midpoint == 2.25j
print("closed cubic: chord length 0; true midpoint height", midpoint.imag)
