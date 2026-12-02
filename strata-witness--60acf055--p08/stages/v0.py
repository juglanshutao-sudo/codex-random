"""Can a cycle survive substitution back to the actual field context IDs?"""
from collections import defaultdict, deque

# Earlier -> later or explicitly identical portions of a once-whole deposit.
observations = [
    ("E12", "equal", "W12", "section S4"),
    ("W12", "equal", "N12", "plan P7"),
    ("N12", "before", "A03", "sheet 12"),
    ("A03", "before", "E12", "sheet 03"),
]
links = defaultdict(list)
for idx, (a, rel, b, source) in enumerate(observations, start=1):
    links[a].append((b, idx))
    if rel == "equal":
        links[b].append((a, idx))
queue = deque([("E12", [])])
seen = {"E12"}
while queue:
    at, path = queue.popleft()
    if at == "A03":
        break
    for other, idx in links[at]:
        if other not in seen:
            seen.add(other)
            queue.append((other, path + [idx]))
else:
    raise AssertionError("missing route")
cycle = [4] + path
assert cycle == [4, 1, 2, 3]
for idx in cycle:
    a, rel, b, source = observations[idx-1]
    print(f"{idx}  {a} {rel} {b}  [{source}]")
