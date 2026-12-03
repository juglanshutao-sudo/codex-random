"""One detector pixel, two dark exposures and two flat illuminations."""
from statistics import median

bias = median([99, 100, 101])
darks = [(10, 120), (30, 160)]
rate = median((raw - bias) / t for t, raw in darks)
flats = [(2, 904, 1000), (5, 1710, 2000)]
flat = median((raw - bias - rate*t) / illumination for t, raw, illumination in flats)
light = 100 + 40 + 80
correct = (light - bias - 20*rate) / flat
wrong_rate = median(raw / t for t, raw in darks)
double_bias = (light - bias - 20*wrong_rate) / flat
assert abs(correct - 100) < 1e-10
assert abs(double_bias - 100) > 100
print(f"bias={bias} dark_rate={rate:.6f} flat={flat:.6f}")
print(f"science_20s={light} recovered={correct:.6f} truth=100.000000")
print(f"scaled_bias_contaminated_dark={double_bias:.6f} error={double_bias-100:.6f}")
