"""Prototype with two independent expressions, in integer microseconds."""
def main():
    rates = [1000] * 4 + [500] * 3
    increments = [0] + [1_000_000 // rate for rate in rates[1:]]
    times = []
    total = 0
    for step in increments:
        total += step
        times.append(total)
    assert times == [0, 1000, 2000, 3000, 5000, 7000, 9000]
    assert 2503 * 2 - times[4] == 6
    wrong = [(i * 1_000_000 // rate) for i, rate in enumerate(rates)]
    assert wrong[4] == 8000
    print("sample | cumulative us | naive single-rate us")
    for n, (good, bad) in enumerate(zip(times, wrong), 1):
        print(f"{n:>6} | {good:>13} | {bad:>20}")
    print("sample 5 residual: +6 us, trigger-relative DAT: +1006 us")


if __name__ == "__main__":
    main()
