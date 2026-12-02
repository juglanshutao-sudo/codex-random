"""Smallest failing case: a service clock can pass midnight."""
from datetime import date

def elapsed(day, h, m):
    return day.toordinal() * 86400 + h * 3600 + m * 60

friday = date(2025, 1, 3)
saturday = date(2025, 1, 4)
arrival = elapsed(friday, 24, 4)
departure = elapsed(saturday, 0, 7)
assert departure - arrival == 180
limits = [(0, 300), (5, 120)]  # stop pair vs ordered trip pair
slack = departure - arrival - max(limits)[1]
assert slack == 60
print("Friday 24:04 → Saturday 00:07 | wait=180s | trip minimum=120s | slack=60s")
