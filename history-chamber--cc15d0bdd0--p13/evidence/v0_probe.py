"""Try two plausible snapshot strategies on one pause/resume before building the interpreter."""
path = ["session", "edit", "proof"]
child_initial = {"session": "edit", "edit": "draft"}
saved = {"shallow": path[path.index("session") + 1], "deep": path[-1]}

print("input active:", "/".join(path), "| exit session | enter its history")
for kind, state in saved.items():
    restored = state
    while restored in child_initial:
        restored = child_initial[restored]
    print(kind, "saved", state, "restored leaf", restored)
    assert restored == {"shallow": "draft", "deep": "proof"}[kind]
print("counterexample: saving only the leaf for shallow would incorrectly restore proof")
