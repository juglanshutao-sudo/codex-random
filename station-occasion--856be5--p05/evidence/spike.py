"""Discrete hourly oracle for the hand-worked 48h deployment."""
a = set(range(48)) - set(range(8,14)) - set(range(12,16))
b = set(range(10,24))
for i in range(2):
    window = set(range(24*i,24*(i+1)))
    union_hours, device_hours = len(window & (a|b)), len(window&a)+len(window&b)
    assert (union_hours, device_hours) == [(22,30),(24,24)][i]
    print(f"O{i+1}: union={union_hours} h; device sum={device_hours} h")
assert 12 not in a and 12 in b and 24 in a and 48 not in a
print("12h record falls in A outage, valid on B; 24h first belongs to O2.")
