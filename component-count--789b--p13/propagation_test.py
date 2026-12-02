"""Proofs must justify each emitted unit when it occurs, including at conflicts."""
from copy import deepcopy
import json

from counter import count
from replay import check
from validate import make


chain = make(5, [(1,),(-1,2),(-2,3),(-3,4),(4,5)])
valid = count(chain)
assert check(chain, valid)["models"] == "2"
root = valid["nodes"][valid["root"]]
assert root["units"] == [1,2,3,4] and root["free"] == 1
for replacement in ([2,1,3,4], [1,1,3,4], [1,-2,3,4], [1,2,3,5]):
    bad = deepcopy(valid)
    bad["nodes"][bad["root"]]["units"] = replacement
    try:
        check(chain, bad)
    except ValueError as error:
        assert str(error) == "unjustified unit"
    else:
        raise AssertionError(f"accepted an invalid propagation order: {replacement}")
print(json.dumps({"correct_models":2,"free_after_propagation":1,
                  "out_of_order_duplicate_wrong_sign_and_spurious_units_rejected":4}))
