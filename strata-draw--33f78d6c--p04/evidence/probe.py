from math import comb
from statistics import variance
sizes = (480, 360, 240, 120)
groups = [[3*h + (-1)**i for i in range(size)] for h, size in enumerate(sizes)]
allocation = (19, 14, 10, 5)
n = sum(allocation)
N = sum(sizes)
var_s = (1 - n/N) * variance(sum(groups, []))/n
var_p = sum((size/N)**2 * (1 - m/size) * variance(group)/m
            for size, m, group in zip(sizes, allocation, groups))
print(f"toy_exact_proportional_to_srs_mse={var_p/var_s:.6f}")
print(f"rare_pilot_miss_probability={comb(120-6,4)/comb(120,4):.6f}")
