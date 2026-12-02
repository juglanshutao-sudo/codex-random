"""Dense, named-place replay. This verifier does not call the search firing engine."""

from .model import Invalid


def attempt(model, marking, rule):
    for place, needed in rule["take"].items():
        if marking[place] < needed:
            return None, f"{place} 需要 {needed}，当前 {marking[place]}"
    after = {}
    for place in model["places"]:
        after[place] = marking[place] - rule["take"].get(place, 0) + rule["put"].get(place, 0)
        capacity = model.get("capacity", {}).get(place)
        if capacity is not None and after[place] > capacity:
            return None, f"{place} 触发后为 {after[place]}，容量 {capacity}"
    return after, None


def simulate(model, steps):
    rules = {rule["id"]: rule for rule in model["transitions"]}
    marking = {place: model["initial"].get(place, 0) for place in model["places"]}
    markings = [list(marking.values())]
    for number, name in enumerate(steps, start=1):
        if not isinstance(name, str) or name not in rules:
            raise Invalid(f"第 {number} 步含未知变迁 {name!r}")
        following, problem = attempt(model, marking, rules[name])
        if problem is not None:
            raise Invalid(f"第 {number} 步 {name} 无法触发，{problem}")
        marking = following
        markings.append(list(marking.values()))
    choices = {name: attempt(model, marking, rule)[1] for name, rule in rules.items()}
    return markings, choices


def verify(model, witness, kind, target=None):
    if not isinstance(witness, dict) or not isinstance(witness.get("steps"), list):
        raise Invalid("见证缺少 steps 数组")
    actual, choices = simulate(model, witness["steps"])
    claimed = witness.get("markings")
    if not isinstance(claimed, list) or len(actual) != len(claimed):
        raise Invalid("见证中的标识数必须比步数多一")
    for i, (expected, given) in enumerate(zip(actual, claimed)):
        if (not isinstance(given, list) or any(type(n) is not int for n in given)
                or given != expected):
            raise Invalid(f"第 {i} 步标识不符合重放，预期 {expected}")
    if kind == "deadlock" and any(reason is None for reason in choices.values()):
        raise Invalid("见证末端仍有使能变迁")
    if kind == "target" and (target is None or actual[-1] != list(target)):
        raise Invalid("见证末端与目标标识不同")
    return actual
