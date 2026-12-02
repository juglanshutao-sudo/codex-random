"""Offline monophonic piano fingering model. All finger labels are 1..5."""
import csv
import hashlib
import json
import math
import re
import tempfile
from pathlib import Path

FINGERS = range(1, 6)
BLACK = {1, 3, 6, 8, 10}
NATURAL = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def parse_notes(text):
    result = []
    for token in text.split():
        if re.fullmatch(r"[0-9]+", token):
            result.append(int(token))
            continue
        match = re.fullmatch(r"([A-Ga-g])([#b]?)([0-8])", token)
        if not match:
            raise ValueError(f"音高格式有误：{token}，例 C4、Bb3、60")
        name, accidental, octave = match.groups()
        result.append((int(octave) + 1) * 12 + NATURAL[name.upper()]
                      + {"": 0, "#": 1, "b": -1}[accidental])
    check_notes(result)
    return tuple(result)


def check_notes(notes):
    if not notes or any(type(n) is not int or not 21 <= n <= 108 for n in notes):
        raise ValueError("请提供 88 键钢琴范围内的音高（MIDI 21..108）")


def load_rows(path):
    rows = []
    ids = set()
    with Path(path).open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if reader.fieldnames != ["id", "hand", "notes", "fingers"]:
            raise ValueError("TSV 表头须为 id、hand、notes、fingers")
        for lineno, row in enumerate(reader, 2):
            try:
                rid, hand = row["id"], row["hand"]
                if None in row or None in row.values() or not rid.strip() or rid in ids:
                    raise ValueError("列数、ID 或唯一性有误")
                notes = parse_notes(row["notes"])
                fingers = tuple(map(int, row["fingers"].split()))
                if hand not in ("R", "L") or len(fingers) != len(notes) or any(f not in FINGERS for f in fingers):
                    raise ValueError("请检查手别 R/L 以及逐音对应的 1..5 指号")
                rows.append((rid, hand, notes, fingers))
                ids.add(rid)
            except ValueError as exc:
                raise ValueError(f"{path} 第 {lineno} 行：{exc}") from exc
    if not rows:
        raise ValueError("语料为空")
    return rows


def contour(notes):
    delta = tuple(b-a for a, b in zip(notes, notes[1:]))
    return min(delta, delta[::-1], tuple(-x for x in delta), tuple(-x for x in delta[::-1]))


def audit(train, test):
    ids = {row[0] for row in train}
    shapes = {contour(row[2]) for row in train}
    annotations = {}
    for rid, hand, notes, labels in test:
        key = (hand, notes, labels)
        if key in annotations:
            raise ValueError(f"留出参考重复：{rid} 与 {annotations[key]} 的手别、音高和指法相同")
        annotations[key] = rid
        if rid in ids or contour(notes) in shapes:
            raise ValueError(f"训练/留出泄漏：{rid} 的 ID 或整体音程轮廓重复")


def context(notes, hand, i, prev):
    orient = 1 if hand == "R" else -1
    color = int(notes[i] % 12 in BLACK)
    if i == 0:
        delta = (notes[1] - notes[0]) * orient if len(notes) > 1 else 0
        sign = (delta > 0) - (delta < 0)
        return ["start", f"start/{sign}", f"start/{sign}/{color}"]
    delta = (notes[i] - notes[i-1]) * orient
    sign = (delta > 0) - (delta < 0)
    distance = min(abs(delta), 8)
    old_color = int(notes[i-1] % 12 in BLACK)
    key = f"move/{prev}/{sign}"
    return ["move", f"move/{prev}", key, f"{key}/{distance}", f"{key}/{distance}/{old_color}/{color}"]


def fit(rows):
    counts = {}
    histogram = [0] * 5
    for _, hand, notes, fs in rows:
        for i, f in enumerate(fs):
            histogram[f-1] += 1
            for key in context(notes, hand, i, fs[i-1] if i else None):
                counts.setdefault(key, [0]*5)[f-1] += 1
    if not sum(histogram):
        raise ValueError("训练集至少需要一个标注")
    return {"format": "piano-fingers/v1", "backoff_mass": 3, "counts": counts,
            "finger_counts": histogram, "training_pieces": len(rows)}


def distribution(model, notes, hand, i, prev):
    probs = [0.2] * 5
    mass = model["backoff_mass"]
    for key in context(notes, hand, i, prev):
        count = model["counts"].get(key)
        if count:
            total = sum(count) + mass
            probs = [(c + mass*p) / total for c, p in zip(count, probs)]
    return probs


def path_score(model, notes, hand, path):
    return sum(math.log(distribution(model, notes, hand, i, path[i-1] if i else None)[f-1])
               for i, f in enumerate(path))


def normalize(values):
    total = sum(values)
    return [v/total for v in values]


def decode(model, notes, hand, pins):
    check_notes(notes)
    if hand not in ("R", "L"):
        raise ValueError("手别须为 R 或 L")
    if any(type(i) is not int or not 0 <= i < len(notes) or type(f) is not int or f not in FINGERS
           for i, f in pins.items()):
        raise ValueError("钉点位置越界或指号不在 1..5")
    start = distribution(model, notes, hand, 0, None)
    permitted = [0 not in pins or pins[0] == f for f in FINGERS]
    delta = [math.log(p) if ok else -math.inf for p, ok in zip(start, permitted)]
    forward = [normalize([p if ok else 0 for p, ok in zip(start, permitted)])]
    parents = []
    transitions = []
    for i in range(1, len(notes)):
        matrix = [distribution(model, notes, hand, i, prev) for prev in FINGERS]
        if i in pins:
            matrix = [[p if f == pins[i] else 0 for f, p in enumerate(row, 1)] for row in matrix]
        transitions.append(matrix)
        new_delta, pred, alpha = [], [], []
        for col in range(5):
            opts = [old + math.log(row[col]) if row[col] else -math.inf
                    for old, row in zip(delta, matrix)]
            best = max(range(5), key=opts.__getitem__)
            new_delta.append(opts[best])
            pred.append(best)
            alpha.append(sum(old * row[col] for old, row in zip(forward[-1], matrix)))
        parents.append(pred)
        forward.append(normalize(alpha))
        delta = new_delta
    state = max(range(5), key=delta.__getitem__)
    score = delta[state]
    states = [state]
    for pred in reversed(parents):
        state = pred[state]
        states.append(state)
    fingers = [s+1 for s in reversed(states)]
    beta = [1.0] * 5
    marginals = [None] * len(notes)
    for i in reversed(range(len(notes))):
        marginals[i] = normalize([a*b for a, b in zip(forward[i], beta)])
        if i:
            beta = normalize([sum(p*b for p, b in zip(row, beta)) for row in transitions[i-1]])
    return {"fingers": fingers, "log_score": score, "marginals": marginals}


def greedy(model, notes, hand):
    fingers = []
    for i in range(len(notes)):
        probs = distribution(model, notes, hand, i, fingers[-1] if fingers else None)
        fingers.append(max(FINGERS, key=lambda f: probs[f-1]))
    return fingers


def passage_agreement(rows):
    """Count each (hand, exact pitches) once, even with several reference paths."""
    by_melody = {}
    for row in rows:
        by_melody.setdefault((row["hand"], row["notes"]), []).append(row)
    methods = ("viterbi", "greedy", "modal")
    names = ("mean_reference_matches", "best_whole_reference_matches", "any_reference_matches")
    totals = {method: dict.fromkeys(names, 0) for method in methods}
    groups = []
    for (hand, notes), refs in by_melody.items():
        labels_at = [set(column) for column in zip(*(r["reference"] for r in refs))]
        scores = {}
        for method in methods:
            hits = [ref["correct"][method] for ref in refs]
            path = refs[0]["prediction"][method]
            values = {
                "mean_reference_matches": sum(hits)/len(hits),
                "best_whole_reference_matches": max(hits),
                "any_reference_matches": sum(f in valid for f, valid in zip(path, labels_at)),
            }
            scores[method] = values
            for name, value in values.items():
                totals[method][name] += value
        groups.append({"hand": hand, "notes": notes, "reference_ids": [r["id"] for r in refs],
                       "disputed_positions_1based": [i for i, labels in enumerate(labels_at, 1) if len(labels)>1],
                       "methods": scores})
    return {"distinct_passages": len(groups), "distinct_notes": sum(len(g["notes"]) for g in groups),
            "reference_rows": len(rows), "methods": totals, "groups": groups}


def evaluate(train, test):
    audit(train, test)
    model = fit(train)
    modal = max(FINGERS, key=lambda f: model["finger_counts"][f-1])
    rows = []
    for rid, hand, notes, labels in test:
        i = len(notes) // 2
        unpinned = decode(model, notes, hand, {})
        pinned = decode(model, notes, hand, {i: labels[i]})
        methods = {"viterbi": unpinned["fingers"], "greedy": greedy(model, notes, hand),
                   "modal": [modal]*len(notes), "one_pin": pinned["fingers"]}
        counts = {method: sum(a == b for a, b in zip(path, labels)) for method, path in methods.items()}
        remaining = {name: sum(a == b for j, (a, b) in enumerate(zip(methods[name], labels)) if i != j)
                     for name in ("viterbi", "one_pin")}
        rows.append({"id": rid, "hand": hand, "notes": notes, "reference": labels,
                     "prediction": methods, "correct": counts, "free_position_correct": remaining,
                     "pin_1based": [i + 1, labels[i]], "pin_satisfied": methods["one_pin"][i] == labels[i]})
    notes = sum(len(r["notes"]) for r in rows)
    return {"pieces": len(rows), "notes": notes, "free_positions": notes-len(rows),
            "correct": {m: sum(r["correct"][m] for r in rows) for m in ("viterbi", "greedy", "modal")},
            "exact_pieces": {m: sum(r["correct"][m]==len(r["notes"]) for r in rows)
                             for m in ("viterbi", "greedy", "modal")},
            "free_position_correct": {m: sum(r["free_position_correct"][m] for r in rows)
                                      for m in ("viterbi", "one_pin")},
            "pins_satisfied": sum(r["pin_satisfied"] for r in rows),
            "passage_agreement": passage_agreement(rows), "raw": rows}


def fingerprint(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(value, path=None):
    content = json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n"
    if path is None:
        print(content, end="")
    else:
        destination = Path(path).resolve()
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=destination.parent,
                                             prefix=".piano-", delete=False) as stream:
                tmp = Path(stream.name)
                stream.write(content)
            tmp.replace(destination)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
