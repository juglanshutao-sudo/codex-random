"""Exclude every shorter path by rebuilding strictly shallower layers from the model."""

from .model import check_number
from .replay import attempt, verify


def certify(model, witness, kind, target=None, *, max_states=10000):
    """Verify a positive witness and independently audit its length."""
    check_number(max_states, 1, "max_states")
    trace = verify(model, witness, kind, target)
    length = len(trace) - 1
    start = tuple(trace[0])
    parents = {start: None}
    layer = [start]
    omitted = False
    places = model["places"]
    for depth in range(length):
        following_layer = []
        for state in layer:
            named = dict(zip(places, state))
            enabled = False
            for rule in model["transitions"]:
                after, _ = attempt(model, named, rule)
                if after is None:
                    continue
                enabled = True
                if depth + 1 >= length:
                    continue
                dest = tuple(after[p] for p in places)
                if dest in parents:
                    continue
                if len(parents) >= max_states:
                    omitted = True
                    continue
                parents[dest] = state, rule["id"]
                following_layer.append(dest)
            if ((kind == "deadlock" and not enabled)
                    or (kind == "target" and state == tuple(target))):
                steps = []
                markings = [list(state)]
                while parents[state] is not None:
                    state, name = parents[state]
                    steps.append(name)
                    markings.append(list(state))
                shorter = {"steps": steps[::-1], "markings": markings[::-1]}
                verify(model, shorter, kind, target)
                return {"verdict": "shorter", "checked_states": len(parents), "witness": shorter}
        layer = following_layer
        if not layer:
            break
    return {"verdict": "unknown" if omitted else "shortest", "checked_states": len(parents)}
