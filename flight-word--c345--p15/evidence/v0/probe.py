"""V0: finite-window scheduling feasibility, with no periodic identity solver."""
def inspect(word, count=9):
    delays = tuple(map(int, word))
    schedule = {}
    for t in range(-max(delays), count):
        h = delays[t % len(delays)]
        if h and 0 <= t + h < count:
            schedule.setdefault(t + h, []).append(t)
    return [(t, "R" if t % 2 == 0 else "L", delays[t % len(delays)],
             schedule.get(t, [])) for t in range(count)]

if __name__ == "__main__":
    for word in ("3", "423", "501", "432"):
        print(word, inspect(word))
