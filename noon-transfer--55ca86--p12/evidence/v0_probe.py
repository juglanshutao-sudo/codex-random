"""Independent hand-sized boundary experiment. No imports from the final engine."""
from datetime import datetime, timedelta

rail = datetime(1897, 9, 23, 12)
mean = rail + timedelta(minutes=-2*4)
sun = mean + timedelta(minutes=3)
print("R / M / S", *[x.strftime("%H:%M") for x in [rail,mean,sun]])
assert [mean.minute,sun.minute] == [52,55]
start = datetime(1897,9,23,23,50) + timedelta(minutes=8+4)
print("first boardable", start.isoformat(timespec="minutes"))
assert start == datetime(1897,9,24,0,2)
witness = [20 + e - 2 - 8 for e in [-1,0,1]]
for departure,expected in [(10,2),(11,3)]:
    hits = sum(t <= departure for t in witness)
    print("06:%02d" % departure, "gate minutes", witness, "compatible", hits, "/ 3")
    assert hits == expected
