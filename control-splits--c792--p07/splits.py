"""Control Splits — review one course from an IOF XML 3.0 ResultList."""
import argparse
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

NS = {"": "http://www.orienteering.org/datastandard/3.0"}
TIMED = {"OK", "MissingPunch", "DidNotFinish"}


def field(node, path):
    return (node.findtext(path, "", NS) or "").strip() if node is not None else ""


@dataclass
class Point:
    value: Decimal | None
    source: str
    issue: str = ""


def seconds(raw, source):
    try:
        value = Decimal(raw)
        if value.is_finite() and 0 <= value <= Decimal("1e12") and value.as_tuple().exponent >= -12:
            return Point(value, source)
    except InvalidOperation:
        pass
    return Point(None, source, "time absent" if not raw else "invalid seconds")


@dataclass
class Runner:
    key: str
    name: str
    status: str
    codes: tuple
    punches: list
    extras: list
    total: Point
    count: int | None


def load(data):
    root = ET.fromstring(data)
    if root.tag != "{" + NS[""] + "}ResultList" or root.get("iofVersion") != "3.0":
        raise ValueError("Expected an IOF 3.0 ResultList with its namespace and iofVersion.")
    groups = {}
    for ci, cls in enumerate(root.findall("ClassResult", NS), 1):
        class_name = field(cls, "Class/Name") or f"Class {ci}"
        class_courses = cls.findall("Course", NS)
        for pi, person in enumerate(cls.findall("PersonResult", NS), 1):
            name = " ".join(filter(None, [field(person, "Person/Name/Given"), field(person, "Person/Name/Family")]))
            for ri, result in enumerate(person.findall("Result", NS), 1):
                race = result.get("raceNumber", "1")
                course = result.find("Course", NS)
                if course is None:
                    choices = [c for c in class_courses if c.get("raceNumber", "1") == race]
                    if len(choices) > 1:
                        raise ValueError(f"Ambiguous class-level course for {class_name}, race {race}.")
                    course = choices[0] if choices else None
                cid, cname = field(course, "Id"), field(course, "Name")
                count = field(course, "NumberOfControls")
                key = (ci, class_name, race, cid, cname)
                group = groups.setdefault(key, [])
                codes, punches, extras = [], [], []
                for si, split in enumerate(result.findall("SplitTime", NS), 1):
                    code = field(split, "ControlCode")
                    state = split.get("status", "OK")
                    source = f"SplitTime[{si}]"
                    if state == "Additional":
                        extras.append({"source": source, "code": code, "seconds_as_written": field(split, "Time") or None})
                        continue
                    if not code or state not in ("Missing", "OK"):
                        raise ValueError(f"{name} {source} has a missing code or unsupported status {state!r}.")
                    point = seconds(field(split, "Time"), source)
                    if state == "Missing":
                        point = Point(None, source, "missing punch")
                    codes.append(code)
                    punches.append(point)
                group.append(Runner(f"C{ci}/P{pi}/R{ri}", name or f"Person {pi}", field(result, "Status"),
                                    tuple(codes), punches, extras, seconds(field(result, "Time"), "Result/Time"),
                                    int(count) if count else None))
    if not groups:
        raise ValueError("No individual race results. Team results are outside the supported event type.")
    return field(root, "Event/Name"), list(groups.items())


def choose_course(runners, requested):
    counts = {r.count for r in runners if r.count is not None}
    if len(counts) > 1:
        raise ValueError("Conflicting declared control counts within one course.")
    if requested:
        sequence = tuple(requested)
        source = "operator"
    else:
        # IOF split arrays include explicit Missing entries even for mispunches.
        layouts = {r.codes for r in runners if r.status == "OK" and r.codes}
        if len(layouts) != 1:
            raise ValueError("Need one shared OK control sequence. Verify the course and supply --controls.")
        sequence = layouts.pop()
        source = "matching OK split lists"
    if counts and len(sequence) != next(iter(counts)):
        raise ValueError("Sequence length disagrees with the IOF course control count.")
    return sequence, source


def earliest_indices(observed, course):
    positions = []
    cursor = 0
    for code in observed:
        while cursor < len(course) and course[cursor] != code:
            cursor += 1
        if cursor == len(course):
            return None
        positions.append(cursor)
        cursor += 1
    return positions


def align(runner, course):
    if runner.codes == course:
        return runner.punches.copy()
    if not runner.codes:
        return [Point(None, "", "no split records") for _ in course]
    # Full finishers with a different layout could have run another fork.
    if runner.status == "OK":
        return [Point(None, "", "different OK course sequence") for _ in course]
    early = earliest_indices(runner.codes, course)
    if early is None:
        return [Point(None, "", "incompatible control order") for _ in course]
    reverse = earliest_indices(runner.codes[::-1], course[::-1])
    late = [len(course)-1-i for i in reversed(reverse)]
    points = [Point(None, "", "no recorded visit") for _ in course]
    for code, point, first, last in zip(runner.codes, runner.punches, early, late):
        if first == last:
            points[first] = point
            continue
        for pos in range(first, last+1):
            if course[pos] == code:
                points[pos] = Point(None, "", "ambiguous repeated visit")
    return points


def invalidate_inversions(points):
    # Crossing a missing punch must never conceal a backwards clock.
    high = None
    low = None
    suspect = set()
    for i, p in enumerate(points):
        if p.value is not None:
            if high is not None and p.value < high:
                suspect.add(i)
            high = p.value if high is None else max(high, p.value)
    for i in reversed(range(len(points))):
        v = points[i].value
        if v is not None:
            if low is not None and v > low:
                suspect.add(i)
            low = v if low is None else min(low, v)
    return [Point(None, p.source, "nonmonotone cumulative time") if i in suspect else p
            for i, p in enumerate(points)]


def number(value):
    if value is None:
        return None
    if value == value.to_integral_value():
        return str(int(value))
    return format(value.normalize(), "f")


def describe(p):
    return {"source": p.source or None, "seconds": number(p.value), "issue": p.issue or None}


def review(group, requested=None):
    (ci, cname, race, cid, course_name), runners = group
    course, reference = choose_course(runners, requested)
    counts, seen = Counter(course), Counter()
    labels = ["Start"]
    for code in course:
        seen[code] += 1
        labels.append(f"{code}#{seen[code]}" if counts[code] > 1 else code)
    labels.append("Finish")
    metadata = []
    columns = [[] for _ in labels[1:]]
    for r in runners:
        start = Point(Decimal(0), "start origin")
        finish = r.total if r.status in {"OK", "MissingPunch"} else Point(None, "Result/Time", "no eligible finish")
        points = invalidate_inversions([start, *align(r, course), finish])
        metadata.append({"id": r.key, "name": r.name, "status": r.status, "additional_punches": r.extras,
                         "endpoints": [describe(p) for p in points]})
        for col, (before, after) in zip(columns, zip(points, points[1:])):
            reasons = []
            if r.status not in TIMED:
                reasons.append("result status excluded")
            reasons.extend(dict.fromkeys(p.issue for p in (before, after) if p.issue))
            if not reasons and after.value == before.value:
                reasons.append("zero elapsed at reported resolution")
            elapsed = None if reasons else after.value - before.value
            col.append((elapsed, r.key, reasons))
    legs = []
    losses = {r.key: [] for r in runners}
    for index, col in enumerate(columns, 1):
        times = sorted(t for t, _, _ in col if t is not None)
        ranks = {}
        for rank, duration in enumerate(times, 1):
            ranks.setdefault(duration, rank)
        best = times[0] if times else None
        entries = []
        for t, key, reasons in sorted(col, key=lambda row: (row[0] is None, row[0], row[1])):
            if t is not None:
                losses[key].append(t - best)
            entries.append({"id": key, "seconds": number(t), "rank": ranks.get(t),
                            "behind_best_seconds": number(t-best) if t is not None else None, "issues": reasons})
        legs.append({"leg": index, "from": labels[index-1], "to": labels[index],
                     "timed": len(times), "best_seconds": number(best), "entries": entries})
    for person in metadata:
        known = losses[person["id"]]
        person.update(timed_legs=len(known), known_behind_best_seconds=number(sum(known)) if known else None,
                      complete_behind_best_seconds=number(sum(known)) if len(known) == len(legs) else None)
    return {"class": cname, "race": race, "course": course_name or None, "course_id": cid or None,
            "reference": reference, "controls": list(course), "runners": metadata, "legs": legs}


def display(report):
    print(f"{report['event']} | {report['class']} | {report['course'] or 'unnamed course'} | race {report['race']}")
    print("Rank   Leg s   Behind best s   Runner")
    people = {r["id"]: r for r in report["runners"]}
    for leg in report["legs"]:
        print(f"\n{leg['leg']:>2}. {leg['from']} → {leg['to']}   ({leg['timed']} timed)")
        for e in leg["entries"]:
            r = people[e["id"]]
            issue = " / ".join(e["issues"])
            print(f"{e['rank'] or '—':>4} {e['seconds'] or '—':>7} {e['behind_best_seconds'] or '—':>15}   {r['name']} [{r['status']}] {issue}".rstrip())
    print("\nRunner                Legs timed   Behind best on timed legs (s)")
    for person in report["runners"]:
        coverage = f"{person['timed_legs']}/{len(report['legs'])}"
        print(f"{person['name']:<22}{coverage:>7}   {person['known_behind_best_seconds'] or '—'}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml", type=Path)
    parser.add_argument("--list", action="store_true", help="show numbered class/race/course groups")
    parser.add_argument("--group", type=int, help="group number from --list")
    parser.add_argument("--controls", nargs="+", help="verified ordered control codes, including repeated visits")
    parser.add_argument("--json", action="store_true", help="emit an auditable machine-readable report")
    args = parser.parse_args(argv)
    try:
        data = args.xml.read_bytes()
        event, groups = load(data)
        if args.list:
            for i, ((_, cls, race, cid, name), rows) in enumerate(groups, 1):
                print(f"{i}\t{cls}\trace {race}\t{name or 'unnamed course'} (ID {cid or 'unknown'})\t{len(rows)} results")
            return 0
        index = args.group if args.group is not None else (1 if len(groups) == 1 else 0)
        if not 1 <= index <= len(groups):
            raise ValueError("Select a group with --group NUMBER. Use --list to see the choices.")
        report = review(groups[index-1], args.controls)
        report.update(event=event, input_sha256=hashlib.sha256(data).hexdigest())
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            display(report)
        return 0
    except (ValueError, OSError, ET.ParseError) as exc:
        print(f"control-splits: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
