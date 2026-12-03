"""One simultaneous transaction on immutable INPUT column numbers."""
old = [(1,), (2,), (3,), (4,), (5,)]
ops = ["*x", "*^", "*+", "*-", "*x"]
# Calculate which old columns each new column reads from. None = new birth.
exchange = [i for i, op in enumerate(ops) if op == "*x"]
links = []
for i, op in enumerate(ops):
    if op == "*x":
        links.append(exchange[1 - exchange.index(i)])
    elif op == "*^":
        links.extend((i, i))
    elif op == "*+":
        links.extend((i, None))
    elif op != "*-":
        links.append(i)
observed = [old[i] if i is not None else (6,) for i in links]
expected = [(5,), (2,), (2,), (3,), (6,), (1,)]
print("before", old, "operators", ops)
print("input indexes", links)
print("expected", expected)
print("actual  ", observed)
assert observed == expected
merged = tuple(sorted(set().union(*observed[1:4])))
print("next merge columns 2..4", merged)
assert merged == (2, 3)
