def charge(kind):
    amount = 10
    if kind in {"night", "storm"}:
        amount += 4
    if kind == "storm":
        amount += 7
    if kind == "staff":
        amount -= 3
    if kind == "weekend":
        amount += 2
    return amount


def dormant():
    return 999


def trace_note():  # pragma: no cover
    return "traced"
