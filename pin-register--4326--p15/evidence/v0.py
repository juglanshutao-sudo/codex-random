"""同沿互换的最小反例；只用整数和字典建立可手核的原型。"""
from itertools import permutations

for order in permutations(("a", "b")):
    old = {"a": 1, "b": 0}
    source = {"a": "b", "b": "a"}
    sampled = {name: old[source[name]] for name in order}
    inplace = old.copy()
    for name in order:
        inplace[name] = inplace[source[name]]
    print("order=%s atomic=%d%d inplace=%d%d" %
          ("".join(order), sampled["a"], sampled["b"], inplace["a"], inplace["b"]))
    assert (sampled["a"], sampled["b"]) == (0, 1)
    assert len(set(inplace.values())) == 1
