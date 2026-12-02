"""A twelve-bead hand-check of a half-pitch seam, independent of the CLI."""
rows = ["ABCD", "EFGH", "IJKL"]
for step, expected in [(1, "KJILGFEHDCBA"), (-1, "KLIJFGHEBCDA")]:
    positions = [(r, ((-step*r)//2 + step*k) % 4) for r in range(3) for k in range(4)]
    load = "".join(rows[r][c] for r, c in reversed(positions))
    assert len(set(positions)) == 12 and load == expected
    print(f"direction {step:+d}: {load} / 12 unique chart cells")
