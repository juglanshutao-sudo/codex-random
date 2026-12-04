"""Independent numbered-strip enumeration for the R1 three-window observation.

Only standard Python and the original synthetic observation sheet are inputs.
Default: recalculate and compare with the archived report. --write: refresh it.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "evidence/r1/observations.json"
OUT = ROOT / "evidence/r1/oracle.json"

# Each list gives the old occupant read by each new position in a four-strip window.
PULL = {"C": (0, 2, 1, 3), "T": (1, 0, 3, 2)}
# Zero-based (start, end) of the strip on TOP, reading the operation forwards.
TOP = {"C": ((1, 2),), "T": ((1, 0), (3, 2))}


def move(order, action, window_start, backwards=False):
    lo = window_start - 1
    old = order[lo:lo + 4]
    permutation = PULL[action]
    if backwards:
        permutation = [permutation.index(i) for i in range(4)]
    edges = []
    for start, end in TOP[action]:
        if backwards:
            start, end = end, start
        edges.append({"over": old[start], "under": old[end],
                      "from": lo + start + 1, "to": lo + end + 1})
    new = "".join(old[i] for i in permutation)
    return order[:lo] + new + order[lo+4:], edges


def enumerate_history(initial_order, schedule, skip):
    order = initial_order
    forward = []
    for step, (pin, action, window) in enumerate(schedule, 1):
        following, edges = (move(order, action, window) if step != skip else (order, []))
        forward.append({"step": step, "pin": pin, "action": action,
                        "omitted": step == skip, "order": following, "crossings": edges})
        order = following

    tail = order
    reverse = []
    for step in range(len(schedule), 0, -1):
        pin, action, window = schedule[step-1]
        restored, edges = (move(order, action, window, backwards=True)
                           if step != skip else (order, []))
        assert restored == (initial_order if step == 1 else forward[step-2]["order"])
        assert sorted(restored) == sorted(initial_order)
        assert edges == [{**e, "from": e["to"], "to": e["from"]}
                         for e in forward[step-1]["crossings"]]
        reverse.append({"step": step, "pin": pin, "action": action,
                        "omitted": step == skip, "before_undo": order,
                        "after_undo": restored, "crossings": edges})
        order = restored
    assert order == initial_order
    return {"tail": tail, "forward": forward, "reverse": reverse}


def predict(history, observation, colors):
    kind = observation["record"]
    if kind in ("tail_id", "tail_color"):
        bobbin = history["tail"][observation["position"] - 1]
        return colors[bobbin] if kind == "tail_color" else bobbin
    crossings = history["forward"][observation["step"] - 1]["crossings"]
    if not crossings:
        return "none"
    edge = crossings[observation["slot"] - 1]
    if kind == "crossing_over_id":
        return edge["over"]
    if kind == "crossing_direction":
        return "right-over-left" if edge["from"] > edge["to"] else "left-over-right"
    raise ValueError(kind)


def report(sheet):
    initial = sheet["initial_order"]
    colors = sheet["colors_by_id"]
    schedule = [(p["name"], a, p["window_start"]) for p in sheet["pins"] for a in p["actions"]]
    histories = {i: enumerate_history(initial, schedule, i) for i in range(len(schedule) + 1)}
    truth = sheet["synthetic_truth"]["omitted_step"]
    assert sheet["trace"][0]["order"] == initial
    for manual, calculated in zip(sheet["trace"][1:], histories[truth]["forward"], strict=True):
        assert (manual["step"], manual["order"]) == (calculated["step"], calculated["order"])
        assert manual["crossings"] == [
            f"{e['over']}>{e['under']}@{e['from']}→{e['to']}" for e in calculated["crossings"]]

    checks = sheet["observations_in_order"]
    stages = {"blank": list(histories)}
    remaining = list(histories)
    for stage, check in zip(("tail_id", "tail_color", "crossing"), checks[:3], strict=True):
        remaining = [i for i in remaining if predict(histories[i], check, colors) == check["value"]]
        stages[stage] = remaining
    assert stages == {"blank": list(range(10)), "tail_id": [0,2,3,4,5,6,7,8,9],
                      "tail_color": [4,5,8], "crossing": [4,5]}

    # Stronger than checking only the UI whitelist: outside the cover, even every
    # labelled strip position and complete top/bottom crossing record are identical.
    hidden = sheet["occlusion"]["hidden_steps"]
    def visible_trace(history):
        return [(step["order"], step["crossings"]) for step in history["forward"]
                if step["step"] not in hidden]
    surviving = [histories[i] for i in remaining]
    assert visible_trace(surviving[0]) == visible_trace(surviving[1])
    assert surviving[0]["tail"] == surviving[1]["tail"]
    stages["occluded"] = remaining
    assert checks[3]["value"] is None
    stages["opened_unknown"] = remaining
    groups = defaultdict(list)
    for i in remaining:
        groups[predict(histories[i], checks[3], colors)].append(i)
    stages["opened_none"] = groups[checks[4]["value"]]
    stages["opened_right"] = groups[sheet["occlusion"]["alternative_reading"]["value"]]
    assert stages["opened_none"] == [4] and stages["opened_right"] == [5]

    partitions = []
    for check in [*sheet["occlusion"]["remaining_controls"], sheet["occlusion"]["visible_again"]]:
        predicted = defaultdict(list)
        for i in remaining:
            predicted[predict(histories[i], check, colors)].append(i)
        partitions.append({"check": check, "groups": dict(predicted),
                           "largest_group_size": max(map(len, predicted.values()))})
    assert [p["largest_group_size"] for p in partitions] == [2,2,1]
    return {"license": sheet["provenance"]["license"], "source": "observations.json",
            "missing_step_key": "0 means all actions executed; 1–9 mean one whole action omitted",
            "stages": stages, "visible_partitions": partitions,
            "occluded_counterexample": {
                "histories": remaining, "hidden_steps": hidden,
                "same_complete_orders_and_crossings_at": [i for i in range(1,10) if i not in hidden],
                "common_tail": surviving[0]["tail"]
            },
            "histories": {str(i): h for i,h in histories.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    data = report(json.loads(RAW.read_text(encoding="utf-8")))
    if args.write:
        OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert json.loads(OUT.read_text(encoding="utf-8")) == data, "archived oracle differs"
    print("10 histories, 90 inverse actions, 9 manual rows, and 8 diagnostic stages checked.")
    for stage, candidates in data["stages"].items():
        print(stage, candidates)
