"""Independent feasibility probe on the two published Dyson–Falk landmarks."""

for modulus, published in ((29, 7), (161, 24)):
    x1, y1, x2, y2 = 1, 0, 0, 1
    for step in range(1, 3 * modulus + 1):
        x1, y1 = (x1 + y1) % modulus, (x1 + 2 * y1) % modulus
        x2, y2 = (x2 + y2) % modulus, (x2 + 2 * y2) % modulus
        if (x1, y1, x2, y2) == (1, 0, 0, 1):
            break
    assert step == published
    print(f"N={modulus} first simultaneous basis return={step} published={published}")
