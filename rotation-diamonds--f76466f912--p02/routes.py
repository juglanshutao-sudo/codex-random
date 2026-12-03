"""Construct and check a sequence of local squares between two maximal chains."""
from engine import replay


def extreme_order(graph, largest):
    choices = {}
    for edge in graph["edges"]:
        choices.setdefault(edge["source"], []).append((edge["rotation"], edge["target"]))
    route, state = [], graph["start"]
    while state != graph["end"]:
        move, state = (max if largest else min)(choices[state])
        route.append(move)
    return route


def positions_to_moves(graph, indices, largest=False):
    if indices is None:
        return extreme_order(graph, largest)
    rotations = graph["rotations"]
    if any(i < 0 or i >= len(rotations) for i in indices):
        raise ValueError(f"rotation index must be in range(0, {len(rotations)})")
    return [rotations[i] for i in indices]


def complete_trace(graph, moves):
    states = replay(graph, moves)
    if states[-1] != graph["end"]:
        raise ValueError("a complete route must reach the terminal stable matching")
    return states


def connect(graph, source, target):
    before = complete_trace(graph, source)
    complete_trace(graph, target)
    current = list(source)
    steps = []
    for i, move in enumerate(target):
        pos = current.index(move)
        while pos > i:
            j = pos - 1
            left, right = current[j:pos + 1]
            current[j:pos + 1] = [right, left]
            after = complete_trace(graph, current)
            if before[:j + 1] != after[:j + 1] or before[j + 2:] != after[j + 2:]:
                raise RuntimeError("swap changed a matching outside its square")
            steps.append(dict(position=j, swapped=[left, right], start=before[j],
                              old_middle=before[j + 1], new_middle=after[j + 1], end=after[j + 2]))
            before = after
            pos -= 1
    return dict(source=list(source), target=list(target), swaps=len(steps), steps=steps)


def verify_route(graph, certificate):
    """Check external moves locally against an independently certified cover graph."""
    if not isinstance(certificate, dict):
        raise ValueError("certificate must be a JSON object")
    for name in ("source", "target"):
        if not isinstance(certificate.get(name), list) or not all(isinstance(x, str) for x in certificate[name]):
            raise ValueError(f"{name} must be a list of rotations")
    source, target = certificate["source"], certificate["target"]
    states = complete_trace(graph, source)
    complete_trace(graph, target)
    current = source[:]
    steps = certificate.get("steps")
    if not isinstance(steps, list) or type(certificate.get("swaps")) is not int or certificate["swaps"] != len(steps):
        raise ValueError("inconsistent swap count")
    transitions = {(e["source"], e["rotation"]): e["target"] for e in graph["edges"]}
    for step in steps:
        j = step.get("position") if isinstance(step, dict) else None
        if type(j) is not int or not 0 <= j < len(current) - 1:
            raise ValueError("invalid swap position")
        a, b = current[j:j + 2]
        start, old, end = states[j:j + 3]
        new = transitions.get((start, b))
        if new is None or new == old or transitions.get((new, a)) != end:
            raise ValueError("claimed swap has no matching square")
        expected = dict(position=j, swapped=[a,b], start=start, old_middle=old, new_middle=new, end=end)
        if step != expected:
            raise ValueError("incorrect square witness")
        states[j+1] = new
        current[j:j+2] = [b, a]
    if current != target:
        raise ValueError("sequence of swaps does not reach target route")
    # Changing adjacent rotations can correct at most one inversion per step.
    order = {move: i for i, move in enumerate(target)}
    distance = sum(order[a] > order[b] for i, a in enumerate(source) for b in source[i+1:])
    return dict(valid=True, swaps=len(steps), inversion_distance=distance, shortest=len(steps) == distance)
