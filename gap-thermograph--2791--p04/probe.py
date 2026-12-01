"""V0 hand-check: can two boundary samples discriminate a hidden thermal pulse?"""
import math

length = 40
base = 5
amplitude = 6
threshold = 8
for spacing in (0.2, 0.05):
    n = round(length / spacing)
    samples = [base + amplitude * math.sin(math.pi * (i + 0.5) / n) ** 2 for i in range(n)]
    above = sum(x > threshold for x in samples) * spacing
    print(f"midpoint step={spacing:g} min, hidden={above:.6f} min, flat=0 min")
print("both visible endpoints=(5, 5) C, linear=0 min, hold=0 min")
print("identified pair distance=20 min, minimax absolute-error lower bound=10 min")
