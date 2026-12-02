"""Can small inverse edits recover a loop's taken jump and emitted values?"""
from copy import deepcopy

# Two traversals of the same PC. One branch is taken and the other falls through.
code = ["emit", "dec", "jnz", "halt"]
state = {"pc": 0, "n": 2, "out": [], "halted": False}
snapshots = []
journal = []
while not state["halted"]:
    snapshots.append(deepcopy(state))
    pc, n = state["pc"], state["n"]
    op = code[pc]
    journal.append((pc, op, n if op == "dec" else None))
    state["pc"] += 1
    if op == "emit":
        state["out"].append(n)
    elif op == "dec":
        state["n"] -= 1
    elif op == "jnz" and n:
        state["pc"] = 0
    elif op == "halt":
        state["halted"] = True
print("forward pcs:", [s["pc"] for s in snapshots], "output:", state["out"])
while journal:
    pc, op, previous = journal.pop()
    if op == "emit":
        state["out"].pop()
    elif op == "dec":
        state["n"] = previous
    elif op == "halt":
        state["halted"] = False
    state["pc"] = pc
    assert state == snapshots.pop()
print("7 inverse edits matched snapshots; rewind:", state)
