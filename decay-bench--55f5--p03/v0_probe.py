"""Analytic feasibility check for endpoint bias, with known floor and slope."""
import json
import math

fs = 8000
rt_s = 0.7
ratio = 10 ** (-6 / (fs * rt_s))
floor = 10 ** (-35 / 10)
n = round(1.8 * rt_s * fs)
cut = round(math.log(floor) / math.log(ratio))
# Chosen exactly at the 25 dB position of the generating decay.
start = round(math.log(10 ** -2.5) / math.log(ratio))
oracle = ratio ** start / (1 - ratio)
raw = sum(ratio ** i + floor for i in range(start, n))
compensated = sum((ratio ** i + floor) - floor for i in range(start, cut))
compensated += ratio ** cut / (1 - ratio)
print(json.dumps({
    "scope": "expected power envelope, oracle floor and slope; no estimated parameters",
    "relative_raw_bias_at_minus25dB": raw / oracle - 1,
    "relative_oracle_bias_at_minus25dB": compensated / oracle - 1,
    "criterion": "abs(oracle bias) < 1e-9 and raw bias > 0.1",
    "passed": abs(compensated / oracle - 1) < 1e-9 and raw / oracle - 1 > 0.1
}, indent=2))
