"""Small witness for time ordering. Times in seconds since UTC midnight."""
times = [86396, 86398, 1, 0, 4, 4, 8]
previous = times[0]
day = 0
naive = []
for second in times:
    if second < previous:
        day += 1
    naive.append(day * 86400 + second)
    previous = second

anchor = None
day = 0
kept = []
quarantined = []
for i, second in enumerate(times):
    if anchor is not None:
        if anchor >= 23 * 3600 and second < 3600:
            day += 1
        elif second <= anchor:
            quarantined.append(i)
            continue
    kept.append(day * 86400 + second)
    anchor = second

print(f"naive span: {naive[-1] - naive[0]} s; apparent day changes: {naive[-1] // 86400}")
print(f"anchor span: {kept[-1] - kept[0]} s; inferred day changes: {day}")
print(f"quarantined indexes: {quarantined}")
assert (kept[-1] - kept[0], day, quarantined) == (12, 1, [3, 5])
