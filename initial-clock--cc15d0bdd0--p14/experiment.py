"""Execute the finite, predeclared comparisons in evidence/protocol.md."""
import itertools
import json
import sys
sys.dont_write_bytecode = True
from pathlib import Path
from language import compile_node
from machine import Machine


def compare_windows():
    node = compile_node("node w(show: bool; x: int) returns(y: int); let y = if show then pre x else -1; tel")
    xs = [8, 13, 21, 34]
    cases = []
    for flags in itertools.product([False, True], repeat=4):
        machine = Machine(node)
        expected, actual, gated = [], [], []
        last_open = None
        for t, (show, x) in enumerate(zip(flags, xs)):
            expected.append((xs[t - 1] if t else None) if show else -1)
            y = machine.step({"show": show, "x": x})["outputs"]["y"]
            actual.append(None if isinstance(y, dict) else y)
            gated.append(last_open if show else -1)
            if show:
                last_open = x
        cases.append(dict(flags=flags, expected=expected, actual=actual, gated=gated))
    return cases


def compare_order():
    equations = {"alto": "1 -> pre bass", "bass": "4 -> pre alto", "beat": "0 -> pre beat + 1"}
    cases = []
    for order in itertools.permutations(equations):
        body = " ".join(f"{name} = {equations[name]};" for name in order)
        machine = Machine(compile_node(f"node d() returns(alto,bass,beat:int); let {body} tel"))
        actual, baseline, expected = [], [], []
        state = {"alto": 1, "bass": 4, "beat": 0}
        for t in range(8):
            expected.append([4 if t % 2 else 1, 1 if t % 2 else 4, t])
            actual.append(list(machine.step({})["outputs"].values()))
            if t:
                for name in order:
                    if name == "alto":
                        state[name] = state["bass"]
                    elif name == "bass":
                        state[name] = state["alto"]
                    else:
                        state[name] += 1
            baseline.append(list(state.values()))
        cases.append(dict(order=order, expected=expected, actual=actual, in_place=baseline))
    return cases


if __name__ == "__main__":
    windows, orders = compare_windows(), compare_order()
    summary = {"window_cases": len(windows), "window_matches": sum(c["actual"] == c["expected"] for c in windows),
               "gated_disagreements": sum(c["gated"] != c["expected"] for c in windows),
               "order_cases": len(orders), "order_matches": sum(c["actual"] == c["expected"] for c in orders),
               "in_place_disagreements": sum(c["in_place"] != c["expected"] for c in orders)}
    print(json.dumps({"summary": summary, "windows": windows, "orders": orders}, separators=(",", ":")))
    if not (summary["window_matches"] == 16 and summary["gated_disagreements"] > 0 and
            summary["order_matches"] == 6 and summary["in_place_disagreements"] > 0):
        sys.exit(1)
