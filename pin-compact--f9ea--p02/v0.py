"""A four-byte witness for stable sliding versus crossing a pin."""
import json

initial = ".aP."
slid = "a.P."   # a moves from 1 to 0, cost 1
cross = "..Pa"  # a moves from 1 to 3, cost 1
rows = {}
for name, state in (("initial", initial), ("stable", slid), ("cross", cross)):
    assert state.index("P") == 2 and state.count("a") == 1
    # Independent direct enumeration of every all-free address range.
    largest = max(j - i for i in range(5) for j in range(i, 5)
                  if all(cell == "." for cell in state[i:j]))
    rows[name] = {"layout": state, "largest": largest, "bytes_moved": int(state != initial)}
assert rows["stable"]["largest"] == 1 and rows["cross"]["largest"] == 2
print(json.dumps(rows, indent=2))
