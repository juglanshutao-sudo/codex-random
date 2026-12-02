"""Executable V0 experiment: what information do station counts discard?"""
import json
import numpy as np

owner = np.array([2, 0, 2, 0, 2], dtype=np.int16)
bounds = np.array([[0, 10, 20, 30, 40], [2, 12, 22, 32, 42]], dtype=np.int16)
order = np.argsort(owner, kind="stable")
counts = np.bincount(owner, minlength=3)
grouped = np.take(bounds, order, axis=1)
inverse = np.argsort(order)
restored = np.take(grouped, inverse, axis=1)
naive = np.repeat(np.arange(len(counts)), counts)
assert np.array_equal(counts, [2, 0, 3])
assert not np.array_equal(owner, naive)
assert np.array_equal(restored, bounds)
assert np.array_equal(naive[inverse], owner)
print(json.dumps(dict(input=owner.tolist(), counts=counts.tolist(), grouped_to_input=order.tolist(),
                      reconstructed_without_permutation=naive.tolist(), restored_bounds=restored.tolist())))
