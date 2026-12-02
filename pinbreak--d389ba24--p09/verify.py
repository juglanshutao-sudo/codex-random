"""Independent checker for Pinbreak JSON certificates (uses no game engine)."""
from functools import reduce
from operator import xor
import json
import re


def verify(certificate):
    if not isinstance(certificate, dict):
        raise ValueError("证书必须为对象")
    state = certificate.get("board")
    if not isinstance(state, str) or not re.fullmatch(r"[X.]{1,256}", state):
        raise ValueError("证书棋盘格式错误")

    # Full bottom-up recurrence. Try every cut, including both mirror images.
    nim = [0]
    for width in range(1, 1 + max(map(len, state.split(".")))):
        reachable = {nim[pos] ^ nim[width-pos-count]
                     for count in (1,2) for pos in range(width-count+1)}
        nim.append(next(n for n in range(len(reachable)+1) if n not in reachable))

    def position_value(occupancy):
        return reduce(xor, (nim[len(run)] for run in occupancy.split(".")), 0)

    components = [{"start": match.start()+1, "length": len(match[0]), "g": nim[len(match[0])]}
                  for match in re.finditer("X+", state)]
    options = []
    for i in range(len(state)):
        for count in (1,2):
            if state[i:i+count] == "X"*count:
                successor = state[:i] + "."*count + state[i+count:]
                options.append({"start": i+1, "count": count, "next_xor": position_value(successor)})
    expected = {"board":state, "components":components, "xor":position_value(state), "options":options}
    for key, correct in expected.items():
        # JSON canonicalisation preserves the difference between true and 1.
        if json.dumps(certificate.get(key),sort_keys=True) != json.dumps(correct,sort_keys=True):
            raise ValueError(f"证书不符：{key}")
    return len(options)
