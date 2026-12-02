from fractions import Fraction as F

parts = [F(5, 3)] * 3
naive = [round(x) for x in parts]
units = [int(x) for x in parts]
order = sorted(range(len(parts)), key=lambda i: parts[i] - units[i], reverse=True)
for i in order[:5 - sum(units)]:
    units[i] += 1
print("ideal", parts, "independent", naive, "allocation", units)
assert sum(naive) == 6 and sum(units) == 5
flour = F(1720) / F("1.72")
pre = flour / 5
ticket = [pre, pre, flour - pre, flour * F(".70") - pre, flour * F(".02")]
print("preferment + final additions", [int(x) for x in ticket], "sum", sum(ticket))
assert ticket == [200, 200, 800, 500, 20] and sum(ticket) == 1720
