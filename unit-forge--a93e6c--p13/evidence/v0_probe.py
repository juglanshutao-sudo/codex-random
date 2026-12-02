"""V0 independent notebook-sized prototype; decimal values in engineering units."""
from decimal import Decimal as D

cold, hot = D(65), D(105)
rise = hot - cold
correct = rise * D(5) / 9
wrong = (rise - 32) * D(5) / 9
print(f"DOE rise in Fahrenheit degrees: {rise}")
print(f"Kelvin interval: {correct:.12f}")
print(f"Offset misapplied to interval: {wrong:.12f}")
print(f"relative heat-load underestimate: {(1 - wrong / correct):.0%}")
assert rise == 40 and wrong / correct == D("0.2")
