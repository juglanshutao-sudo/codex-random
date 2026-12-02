"""Three-job timing experiment. Run from any directory."""
import csv
import itertools
import sys

JOBS = {"A": ("ink", 2, 7), "B": ("foil", 9, 2), "C": ("ink", 1, 3)}


def trial(order, anticipatory):
    ready1 = ready2 = 0
    previous = None
    for item in order:
        family, p1, p2 = JOBS[item]
        changes = previous is not None and family != previous
        ready1 += 2 * changes + p1
        setup = 7 * changes
        if anticipatory:
            ready2 = max(ready1, ready2 + setup) + p2
        else:
            ready2 = max(ready1, ready2) + setup + p2
        previous = family
    return ready2


writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["order", "setup_after_arrival", "setup_before_arrival_allowed"])
for sequence in itertools.permutations(sorted(JOBS)):
    writer.writerow(["".join(sequence), trial(sequence, False), trial(sequence, True)])
