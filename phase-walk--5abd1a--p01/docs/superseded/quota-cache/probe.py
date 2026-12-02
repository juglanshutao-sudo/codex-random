"""V0: a hand trace; exact unaged counts are solely an informative control."""
from collections import Counter, OrderedDict

stream = [0, 1, 0, 1, 2, 3, 4, 5, 0, 1]
for policy in ("always", "frequency"):
    keys, count, events = OrderedDict(), Counter(), []
    for key in stream:
        count[key] += 1
        if key in keys:
            keys.move_to_end(key)
            events.append("H")
        else:
            events.append("M")
            if len(keys) < 2:
                keys[key] = None
            elif policy == "always" or count[key] > count[next(iter(keys))]:
                keys.popitem(last=False)
                keys[key] = None
    print(policy, "".join(events), list(keys))
    assert "".join(events[-2:]) == {"always": "MM", "frequency": "HH"}[policy]
