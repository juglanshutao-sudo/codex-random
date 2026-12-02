"""Contract-driven four-point grading. Distances remain exact until display."""
import csv
import json
import re
from collections import defaultdict
from fractions import Fraction
from math import ceil, floor

INCHES = {"in": Fraction(1), "yd": Fraction(36), "mm": Fraction(5,127),
          "cm": Fraction(50,127), "m": Fraction(5000,127)}
FIELDS = ["roll","id","kind","at","to","across","size","note"]


def label(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} needs text")
    return value.strip()


def number(value, field, positive=False):
    token = str(value)
    if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{field} requires a nonnegative decimal (up to 12 digits each side)")
    val = Fraction(token)
    if positive and val <= 0:
        raise ValueError(f"{field} must be positive")
    return val


def keys(data, names, where):
    if not isinstance(data, dict) or set(data) != set(names):
        raise ValueError(f"{where} requires exactly these fields: {', '.join(names)}")


def json_file(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON field {key}")
            obj[key] = value
        return obj
    with path.open(encoding="utf-8-sig") as f:
        return json.load(f, parse_float=str, object_pairs_hook=unique)


def contract_from(path):
    data = json_file(path)
    keys(data, ["id","roll_limit_per_100yd2","lot_limit_per_100yd2","hole_rule",
                "continuous_rule","yard_cap"], "contract")
    label(data["id"], "contract id")
    for limit in ["roll_limit_per_100yd2","lot_limit_per_100yd2"]:
        number(data[limit], limit)
    if data["hole_rule"] not in ("always_four","split_25mm"):
        raise ValueError("hole_rule must be always_four or split_25mm")
    if data["continuous_rule"] not in ("four_per_touched_yard","four_once"):
        raise ValueError("continuous_rule must be four_per_touched_yard or four_once")
    if data["yard_cap"] != 4:
        raise ValueError("four-point grading requires yard_cap 4")
    return data


class Roll:
    def __init__(self, data):
        keys(data, ["id","length_unit","width_unit","size_unit","segments"], "roll")
        self.id = label(data["id"], "roll id")
        self.units = [data[k] for k in ("length_unit","width_unit","size_unit")]
        if any(u not in tuple(INCHES) for u in self.units):
            raise ValueError(f"{self.id}: unknown dimension unit")
        self.long, self.cross, self.size = [INCHES[u] for u in self.units]
        self.long /= 36
        if not isinstance(data["segments"], list) or not data["segments"]:
            raise ValueError(f"{self.id}: supply at least one measured segment")
        self.segments = []
        self.area = self.end = Fraction()
        for seg in data["segments"]:
            keys(seg, ["end","width"], f"{self.id} segment")
            end = number(seg["end"], "end", True) * self.long
            width = number(seg["width"], "width", True) * self.cross
            if end <= self.end:
                raise ValueError(f"{self.id}: segment ends must increase")
            self.area += (end - self.end) * width / 36
            self.segments.append((self.end, end, width))
            self.end = end
        self.events = []
        self.ids = set()
        self.yards = defaultdict(list)

    def add(self, row, contract):
        defect = label(row["id"], "defect id")
        if defect in self.ids:
            raise ValueError(f"duplicate defect {self.id}/{defect}")
        self.ids.add(defect)
        at = number(row["at"], "at") * self.long
        across = number(row["across"], "across") * self.cross
        kind = row["kind"]
        if kind not in ("run","mark","hole"):
            raise ValueError("kind must be mark, hole or run")
        if at >= self.end:
            raise ValueError("at must lie inside inspected length")
        stop = at
        if kind == "run":
            if row["size"]:
                raise ValueError("run uses to, leave size empty")
            stop = number(row["to"], "to", True) * self.long
            if not at < stop <= self.end:
                raise ValueError("run requires at < to <= inspected end")
            pts = 4
            rule = contract["continuous_rule"]
        else:
            if row["to"]:
                raise ValueError("point defect uses size, leave to empty")
            size = number(row["size"], "size", True) * self.size
            if kind == "hole":
                rule = contract["hole_rule"]
                pts = 2 if rule == "split_25mm" and size <= 25*INCHES["mm"] else 4
            else:
                pts = 1 + sum(size > bound for bound in (3,6,9))
                rule = ["≤3 in","(3,6] in","(6,9] in",">9 in"][pts-1]
        for left, right, width in self.segments:
            touches = left <= at < right or (at < right and left < stop)
            if touches and across > width:
                raise ValueError("across exceeds the measured width in the affected segment")
        first = floor(at)
        final = ceil(stop)-1 if kind == "run" and rule == "four_per_touched_yard" else first
        if final - first >= 100000:
            raise ValueError("run exceeds 100000 reportable yards; check measurement units")
        for index in range(first,final+1):
            self.yards[index].append((defect,pts))
        self.events.append(dict(id=defect, kind=kind, at=row["at"], to=row["to"],
            across=row["across"], size=row["size"], note=row["note"], rule=rule,
            at_yd=str(at), to_yd=str(stop), across_in=str(across), first_yard=first+1,
            last_yard=final+1, raw=pts*(final-first+1)))

    def grade(self, contract):
        ledger = []
        for index, entries in sorted(self.yards.items()):
            raw = sum(v for _,v in entries)
            ledger.append(dict(yard=index+1, entries=sorted(entries), raw=raw,
                               points=min(raw,contract["yard_cap"])))
        points = sum(y["points"] for y in ledger)
        score = 100*points/self.area
        return dict(id=self.id, units=self.units, area_yd2=str(self.area), length_yd=str(self.end),
            segments=[dict(start_yd=str(a),end_yd=str(b),width_in=str(w)) for a,b,w in self.segments],
            points=points, score_exact=str(score),
            decision="REJECT" if score > number(contract["roll_limit_per_100yd2"],"roll limit") else "ACCEPT",
            defects=sorted(self.events,key=lambda e:(Fraction(e["at_yd"]),e["id"])), yards=ledger)


def observation_rows(path):
    """Keep the start and end physical lines even when the CSV parser rejects a record."""
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, strict=True)
        headers = None
        while True:
            start = reader.line_num + 1
            try:
                cells = next(reader)
            except StopIteration:
                if headers is None:
                    raise ValueError(f"{path.name} line 1: missing CSV header")
                return
            except csv.Error as err:
                end = max(start, reader.line_num)
                where = f"line {start}" if end == start else f"lines {start}–{end}"
                raise ValueError(f"{path.name} {where}: {err}") from err
            if headers is None:
                if sorted(cells) != sorted(FIELDS):
                    raise ValueError(f"{path.name} line {start}: header requires "+",".join(FIELDS))
                headers = cells
            elif cells:
                if len(cells) != len(headers):
                    raise ValueError(f"{path.name} line {start}: wrong number of CSV cells")
                yield start, dict(zip(headers,cells))


def roll_index(records):
    rolls = {}
    for item in records:
        roll = Roll(item)
        if roll.id in rolls:
            raise ValueError(f"duplicate roll {roll.id}")
        rolls[roll.id] = roll
    return rolls


def inspect(manifest, defects, contract_path, candidate_path=None):
    configs = [contract_from(contract_path)]
    if candidate_path is not None:
        configs.append(contract_from(candidate_path))
    data = json_file(manifest)
    keys(data, ["lot","inspector","rolls"], "manifest")
    lot, inspector = (label(data[k],k) for k in ("lot","inspector"))
    if not isinstance(data["rolls"],list) or not data["rolls"]:
        raise ValueError("lot requires at least one inspected roll")
    scenarios = [(cfg, roll_index(data["rolls"])) for cfg in configs]
    for line, row in observation_rows(defects):
        try:
            for cfg, rolls in scenarios:
                if row["roll"] not in rolls:
                    raise ValueError(f"unknown roll {row['roll']}")
                rolls[row["roll"]].add(row, cfg)
        except ValueError as err:
            raise ValueError(f"{defects.name} line {line}: {err}") from err
    grades = [grade_lot(lot, inspector, cfg, rolls) for cfg, rolls in scenarios]
    selected = grades[0]
    if len(grades) == 2:
        selected["comparison"] = compare_contracts(selected, grades[1])
    return selected


def grade_lot(lot, inspector, cfg, rolls):
    results = [r.grade(cfg) for r in rolls.values()]
    points = sum(r["points"] for r in results)
    area = sum(r.area for r in rolls.values())
    score = 100*points/area
    rejected = [r["id"] for r in results if r["decision"] == "REJECT"]
    if score > number(cfg["lot_limit_per_100yd2"], "lot limit"):
        decision, reason = "REJECT", "Lot score exceeds the agreed lot limit."
    elif rejected:
        decision, reason = "RECHECK", "Isolate failed rolls before lot release: "+", ".join(rejected)
    else:
        decision, reason = "ACCEPT", "All rolls and the area-weighted lot meet their limits."
    return dict(lot=lot,inspector=inspector,contract=cfg,points=points,area_yd2=str(area),
                score_exact=str(score),decision=decision,reason=reason,rolls=results)

def compare_contracts(selected, candidate):
    def outcome(result):
        return {key: result[key] for key in ("points","score_exact","decision")}

    rolls = []
    empty = dict(entries=[],raw=0,points=0)
    for before, after in zip(selected["rolls"], candidate["rolls"]):
        a = {v["yard"]: v for v in before["yards"]}
        b = {v["yard"]: v for v in after["yards"]}
        changes = []
        for yard in sorted(a.keys() | b.keys()):
            left, right = a.get(yard,empty), b.get(yard,empty)
            if left != right:
                changes.append(dict(yard=yard,
                    selected={k:left[k] for k in empty},candidate={k:right[k] for k in empty}))
        rolls.append(dict(id=before["id"],selected=outcome(before),candidate=outcome(after),yards=changes))
    return dict(contract=candidate["contract"],selected=outcome(selected),candidate=outcome(candidate),
                candidate_reason=candidate["reason"],rolls=rolls)
