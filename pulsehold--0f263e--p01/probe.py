"""V0: An independent two-outcome hand-check of the value of holding."""
def compare(onboard):
    # A group of eight arrives one minute late or after the two-minute deadline.
    # Equal probabilities; actual t is 1 or 3 min. Fixed next bus at 10 min.
    # Six new passengers/minute at one downstream stop.
    leave = (8 * (10 - 1) + 8 * (10 - 3)) / 2
    wait = ((onboard * 1 + 6 * 1**2) + (onboard * 2 + 6 * 2**2 + 8 * 7)) / 2
    return leave, wait

if __name__ == "__main__":
    for onboard in (12, 100):
        lose, hold = compare(onboard)
        print(f"onboard={onboard:3d} depart={lose:g} hold={hold:g} person-min/pulse")
    assert compare(12) == (64, 61) and compare(100) == (64, 193)
