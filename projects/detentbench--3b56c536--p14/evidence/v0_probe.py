"""Direct aliasing probe. Run with Python 3, no application imports."""
import csv
import sys

states = ("00", "01", "11", "10")
movement = [1] * 12 + [-1] * 4
position = 0
points = [(0, 0, "00")]
for number, delta in enumerate(movement, 1):
    position += delta
    points.append((100 * number, position, states[position % 4]))

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(("poll_us", "time_us", "truth_edges", "AB", "read_edges", "illegal"))
positive = {"0001", "0111", "1110", "1000"}
for period in (100, 200, 300, 400):
    previous, observed, illegal = "00", 0, 0
    for time in range(0, 1600 + period, period):
        _, truth, ab = points[min(time // 100, len(points) - 1)]
        if previous + ab in positive:
            observed += 1
        elif ab + previous in positive:
            observed -= 1
        elif ab != previous:
            illegal += 1
        writer.writerow((period, time, truth, ab, observed, illegal))
        previous = ab
