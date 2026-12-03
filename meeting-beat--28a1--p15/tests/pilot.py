"""V0. Isolate offsets, contradictory return, exchanged tempos and quantization."""
from fractions import Fraction as F

rates = [F(1), F(3, 4), F(1, 2)]
starts = [4 - 4 * r for r in rates]
assert starts == [0, 1, 2]
print("beat 4, offset seconds:", *starts)
after = [s + 8 * r for s, r in zip(starts, rates)]
assert after == [8, 7, 6]
print("constant beat 8 arrivals:", *after)
cycle = [4 * (rates[0] - rates[1]), -8 * (rates[0] - rates[1])]
assert sum(cycle) == -1
print("A->B @4 then B->A @8:", *cycle, "sum:", sum(cycle))
swapped = [s + 6*r + 2*q for s,r,q in zip(starts, rates, reversed(rates))]
assert swapped == [7, 7, 7]
print("switch outer rates at beat 6, arrivals @8:", *swapped)
rate = F(5, 7)
beat_count = 1000001
sample_rate = 22051
once = round(rate * beat_count * sample_rate)
step = round(rate * sample_rate) * beat_count
print("long test samples, one rounding:", once, "stepwise:", step, "error:", step-once)
assert abs(step-once) > 1000
