"""Feasibility probe. Independently specified small split and transfer cases."""
from collections import Counter
from decimal import Decimal

# Each tuple is a transaction total followed by its signed allocations.
for total, allocations in [("-50.10", ["-60.10", "10.00"]),
                           ("120.09", ["150", "-30"])]:
    delta = Decimal(total) - sum(map(Decimal, allocations))
    print(f"{total} less {allocations} = {delta}")

legs = [("A", "B", -100), ("A", "B", -100), ("B", "A", 100),
        ("B", "C", -991), ("C", "B", 991)]
inventory = Counter(legs)
for origin, target, cents in legs:
    forward = inventory[origin, target, cents]
    reverse = inventory[target, origin, -cents]
    print(origin, target, cents, "unique" if forward == reverse == 1 else "review")
