"""Read the replay CSV produced by the method review, with warmup 15."""
import csv
from decimal import Decimal
import sys

last_finish = {}
measured = longer = shorter_wait = 0
with open(sys.argv[1]) as stream:
    for row in csv.DictReader(stream):
        t = Decimal(row["arrival"])
        a, b, chosen = (int(row[k]) for k in ("a", "b", "server"))
        other = b if chosen == a else a
        wait = max(0, last_finish.get(chosen, 0) - t)
        alternate = max(0, last_finish.get(other, 0) - t)
        assert wait == Decimal(row["wait"])
        if t >= 15:
            measured += 1
            if row["wrong"] == "1":
                longer += 1
                shorter_wait += wait < alternate
        last_finish[chosen] = Decimal(row["finish"])
print("measured, longer queue, longer queue with shorter wait:", measured, longer, shorter_wait)
