"""V0: integer-cut recurrence; two occupied leaves need one root split."""
def full_height_pair(sheet, widths, kerf):
    return [p for p in range(1, sheet) if (p, sheet-p-kerf) == widths]

for widths in ((49, 49), (50, 50)):
    coordinates = full_height_pair(100, widths, 2)
    print(f"stock=100x50 kerf=2 parts={widths}: root cut positions {coordinates}")
    assert bool(coordinates) == (widths == (49, 49))
print("49*50*2 + 2*50 =", 49*50*2 + 2*50)
