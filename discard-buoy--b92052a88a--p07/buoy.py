"""Replay committee-approved scores for a single Appendix A fleet."""
import argparse
import csv
import json
import re
import sys
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations, groupby
from operator import itemgetter
from pathlib import Path

RULES = "RRS-2025-2028-Appendix-A-fleet"
COLUMNS = ("boat", "race", "points", "code", "excludable", "note")
CODES = set("DNC DNS OCS ZFP UFD BFD SCP NSC DNF RET DSQ DNE RDG DPI".split()) | {""}


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"repeated JSON field {key!r}")
        obj[key] = value
    return obj


def clean_label(value):
    return (isinstance(value, str) and bool(value.strip()) and
            value == value.strip() and all(ch.isprintable() for ch in value))


def read_series(path):
    config = json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    keys = set("series rules races boats discards authority".split())
    if not isinstance(config, dict) or set(config) != keys:
        raise ValueError(f"series JSON must contain exactly {', '.join(sorted(keys))}")
    for key in ("series", "authority"):
        if not clean_label(config[key]):
            raise ValueError(f"{key} requires a single line of text")
    if config["rules"] != RULES:
        raise ValueError(f"unsupported rules profile {config['rules']!r}")
    for key in ("boats", "races"):
        ids = config[key]
        if (not isinstance(ids, list) or not ids or not all(map(clean_label, ids))
                or len(set(ids)) != len(ids)):
            raise ValueError(f"{key} must be a nonempty list of unique IDs")
    if type(config["discards"]) is not int or not 0 <= config["discards"] < len(config["races"]):
        raise ValueError("discards must be a nonnegative integer leaving at least one counted race")
    return config


@dataclass(frozen=True)
class Score:
    points: Fraction
    code: str
    excludable: bool
    note: str

    def record(self):
        return dict(points=str(self.points), code=self.code, excludable=self.excludable, note=self.note)


def read_scores(path, config):
    rows = {}
    boat_ids, race_ids = set(config["boats"]), set(config["races"])
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        table = csv.DictReader(stream, strict=True)
        if sorted(table.fieldnames or []) != sorted(COLUMNS):
            raise ValueError(f"expected CSV headings {','.join(COLUMNS)}")
        for row in table:
            def reject(message):
                raise ValueError(f"{path} line {table.line_num}: {message}")
            if None in row or None in row.values():
                reject("incorrect field count")
            boat, race, raw, code, flag, note = (row[key].strip() for key in COLUMNS)
            if boat not in boat_ids or race not in race_ids:
                reject(f"unknown boat or race {boat!r}, {race!r}")
            if (boat, race) in rows:
                reject(f"duplicate result for {boat}, {race}")
            if not re.fullmatch(r"[0-9]+(?:\.[0-9]+|/[1-9][0-9]*)?", raw):
                reject(f"expected positive integer, decimal or fraction, got {raw!r}")
            points = Fraction(raw)
            if points <= 0:
                reject("low-point scores in this profile must be positive")
            if code not in CODES or flag not in ("yes", "no"):
                reject("unknown score code or invalid excludable flag (yes/no)")
            if code == "DNE" and flag != "no":
                reject("DNE must be marked excludable=no under 90.3(b)")
            if flag == "no" and not (code == "DNE" or note):
                reject("give the ruling or SI reference in note for a protected score")
            if note and not clean_label(note):
                reject("use a single line for the note")
            rows[boat, race] = Score(points, code, flag == "yes", note)
    for b in config["boats"]:
        for r in config["races"]:
            if (b, r) not in rows:
                raise ValueError(f"missing adjudicated score for {b}, {r}")
    return rows


@dataclass
class Boat:
    boat: str
    scores: list
    dropped: set
    vector: tuple
    net: Fraction

    def ranking_key(self):
        return self.net, self.vector, tuple(s.points for s in reversed(self.scores))


def score_boat(boat, races, rows, quota):
    scores = [rows[boat, race] for race in races]
    eligible = [i for i, s in enumerate(scores) if s.excludable]
    priority = sorted(eligible, key=lambda i: (-scores[i].points, i))
    dropped = set(priority[:quota])
    vector = tuple(sorted(s.points for i, s in enumerate(scores) if i not in dropped))
    return Boat(boat, scores, dropped, vector, sum(vector))


def decision(a, b, races):
    result = dict(boats=[a.boat, b.boat], net=str(a.net))
    for index, (x, y) in enumerate(zip(a.vector, b.vector), start=1):
        if x != y:
            return dict(result, rule="A8.1", winner=a.boat, counted_position=index,
                        points=[str(x), str(y)])
    for i in reversed(range(len(races))):
        x, y = a.scores[i].points, b.scores[i].points
        if x != y:
            return dict(result, rule="A8.2", winner=a.boat, race=races[i],
                        points=[str(x), str(y)], excluded=[i in a.dropped, i in b.dropped])
    return dict(result, rule="shared", winner=None)


def audit(config, rows):
    races = config["races"]
    fleet = sorted((score_boat(b, races, rows, config["discards"]) for b in sorted(config["boats"])),
                   key=Boat.ranking_key)
    standings = []
    previous = None
    for index, b in enumerate(fleet, 1):
        key = b.ranking_key()
        if key != previous:
            rank = index
            previous = key
        standings.append(dict(rank=rank, boat=b.boat, net=str(b.net),
                               gross=str(sum(s.points for s in b.scores)), counted_sorted=list(map(str, b.vector)),
                               excluded=[races[i] for i in sorted(b.dropped)],
                               scores=[dict(race=r, excluded=i in b.dropped, **s.record())
                                       for i, (r, s) in enumerate(zip(races, b.scores))]))
    ties = [decision(a, b, races) for _, group in groupby(fleet, key=lambda b: b.net)
            for a, b in combinations(group, 2)]
    return dict(series=config, standings=standings, ties=ties)


def tie_changes(previous, revised):
    def by_pair(decisions):
        return {tuple(sorted(d["boats"])): d for d in decisions}

    before, after = by_pair(previous), by_pair(revised)
    changes = []
    for pair in sorted(before.keys() | after.keys()):
        old, new = before.get(pair), after.get(pair)
        if old == new:
            continue
        kind = "changed"
        if old is None:
            kind = "created"
        elif new is None:
            kind = "removed"
        changes.append(dict(boats=list(pair), kind=kind, before=old, after=new))
    return changes


def decision_text(d):
    if d is None:
        return "no net-points tie"
    label = " / ".join(d["boats"])
    if d["rule"] == "shared":
        return f"{label} share rank after A8.2"
    if d["rule"] == "A8.1":
        return f"{d['winner']} leads ({label}): A8.1 counted slot {d['counted_position']}, {d['points']}"
    return f"{d['winner']} leads ({label}): A8.2 {d['race']}, {d['points']}, excluded={d['excluded']}"


def compare(config, before, after):
    old, new = audit(config, before), audit(config, after)
    cells = [dict(boat=b, race=r, before=before[b,r].record(), after=after[b,r].record())
             for b in config["boats"] for r in config["races"] if before[b,r] != after[b,r]]
    keys = ("rank", "net", "excluded")
    start = {row["boat"]: row for row in old["standings"]}
    changes = []
    for row in new["standings"]:
        prev = start[row["boat"]]
        if any(row[k] != prev[k] for k in keys):
            changes.append(dict(boat=row["boat"], before={k:prev[k] for k in keys},
                                after={k:row[k] for k in keys}))
    return dict(before=old, after=new, corrected_cells=cells, standing_changes=changes,
                tie_changes=tie_changes(old["ties"], new["ties"]))


def render(report):
    if "after" in report:
        print("CORRECTIONS")
        for c in report["corrected_cells"]:
            print(f"  {c['boat']} / {c['race']}   {c['before']} → {c['after']}")
        print("STANDING CHANGES     rank / net / excluded")
        for c in report["standing_changes"]:
            def summary(state):
                return f"#{state['rank']} / {state['net']} / {', '.join(state['excluded']) or 'none'}"
            print(f"  {c['boat']}   {summary(c['before'])} → {summary(c['after'])}")
        if not report["standing_changes"]:
            print("  none")
        print("TIE DECISION CHANGES")
        if not report["tie_changes"]:
            print("  none")
        for change in report["tie_changes"]:
            print(f"  {change['kind']}   {' / '.join(change['boats'])}")
            print(f"    before   {decision_text(change['before'])}")
            print(f"    after    {decision_text(change['after'])}")
        print()
        report = report["after"]
    conf = report["series"]
    print(f"{conf['series']}   |   {conf['rules']}")
    print(f"Discard allowance {conf['discards']}   |   {conf['authority']}")
    print("Races in order   " + "  ".join(conf["races"]))
    print("Rank  Boat  Net  Gross  Race scores    (excluded)  !protected")
    for s in report["standings"]:
        values = []
        for race in s["scores"]:
            value = race["points"] + race["code"]
            if race["excluded"]:
                value = f"({value})"
            elif not race["excludable"]:
                value += "!"
            values.append(value)
        print(f"{s['rank']:>4}  {s['boat']}  {s['net']}  {s['gross']}   " + "  ".join(values))
    for d in report["ties"]:
        print("  " + decision_text(d))


def read_schedule(path, config):
    schedule = json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    if not isinstance(schedule, dict) or set(schedule) != {"authority", "allowances"}:
        raise ValueError("schedule JSON requires authority and allowances")
    values = schedule["allowances"]
    if not clean_label(schedule["authority"]) or not isinstance(values, list) or not values:
        raise ValueError("provide a schedule authority and a nonempty list of allowances")
    previous = 0
    for n, value in enumerate(values, start=1):
        if type(value) is not int or not previous <= value < n:
            raise ValueError(f"invalid allowance after {n} races: keep at least one race and never decrease")
        previous = value
    final = values[min(len(config["races"]), len(values)) - 1]
    if final != config["discards"]:
        raise ValueError(f"final schedule allowance {final} differs from series discards {config['discards']}")
    return schedule


def history(config, scores, schedule, corrected):
    stages = []
    first_exclusion = first_rank_change = first_tie_change = None
    for n, race in enumerate(config["races"], start=1):
        values = schedule["allowances"]
        quota = values[min(n, len(values)) - 1]
        prefix = dict(config, races=config["races"][:n], discards=quota)
        original = audit(prefix, scores)
        cols = ("boat", "rank", "net", "excluded")
        def compact(snapshot):
            return [{k: row[k] for k in cols} for row in snapshot["standings"]]

        stage = dict(completed=n, race=race, allowance=quota, standings=compact(original))
        if quota and first_exclusion is None:
            first_exclusion = race
        if corrected is not None:
            revised = audit(prefix, corrected)
            stage["corrected_standings"] = compact(revised)
            old_rank = {r["boat"]: r["rank"] for r in original["standings"]}
            changes = [dict(boat=r["boat"], before=old_rank[r["boat"]], after=r["rank"])
                       for r in revised["standings"] if r["rank"] != old_rank[r["boat"]]]
            stage["rank_changes"] = changes
            stage["tie_changes"] = tie_changes(original["ties"], revised["ties"])
            if changes and first_rank_change is None:
                first_rank_change = race
            if stage["tie_changes"] and first_tie_change is None:
                first_tie_change = race
        stages.append(stage)
    report = dict(series=config, schedule=schedule, first_allowance=first_exclusion, stages=stages)
    if corrected is not None:
        report.update(first_corrected_rank_change=first_rank_change, first_corrected_tie_change=first_tie_change)
    return report


def render_history(report):
    print(report["series"]["series"], "|", report["series"]["rules"])
    print("Schedule authority   " + report["schedule"]["authority"])
    print("First allowance   " + (report["first_allowance"] or "none"))
    if "first_corrected_rank_change" in report:
        print("First rank affected by correction   " + (report["first_corrected_rank_change"] or "none"))
        print("First tie decision affected   " + (report["first_corrected_tie_change"] or "none"))
    print("After race   Allowance   Standings (place / boat / net; omitted races in brackets)")
    for stage in report["stages"]:
        entries = []
        for r in stage["standings"]:
            entry = f"#{r['rank']} {r['boat']} {r['net']}"
            if r["excluded"]:
                entry += " [" + ", ".join(r["excluded"]) + "]"
            entries.append(entry)
        print(f"{stage['race']}   {stage['allowance']}   " + "  |  ".join(entries))
        for c in stage.get("rank_changes", []):
            print(f"  revised rank   {c['boat']}   #{c['before']} → #{c['after']}")
        for c in stage.get("tie_changes", []):
            print(f"  tie {c['kind']}   {' / '.join(c['boats'])}   "
                  f"{decision_text(c['before'])} → {decision_text(c['after'])}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    commands = dict(rank="audit a score sheet", compare="audit corrections",
                    history="replay standings after each scored race under a discard schedule")
    for name, description in commands.items():
        p = subs.add_parser(name, help=description)
        p.add_argument("series", help="series JSON")
        p.add_argument("scores", help="original score CSV")
        if name == "compare":
            p.add_argument("corrected", help="corrected full score CSV")
        if name == "history":
            p.add_argument("schedule", help="sailing instructions discard schedule JSON")
            p.add_argument("--corrected", help="corrected full score CSV to compare at each stage")
        p.add_argument("--json", action="store_true", help="write a replayable audit to stdout")
    args = parser.parse_args()
    try:
        config = read_series(args.series)
        before = read_scores(args.scores, config)
        if args.command == "compare":
            report = compare(config, before, read_scores(args.corrected, config))
        elif args.command == "history":
            schedule = read_schedule(args.schedule, config)
            corrected = read_scores(args.corrected, config) if args.corrected else None
            report = history(config, before, schedule, corrected)
        else:
            report = audit(config, before)
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"Cannot score: {exc}\n")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.command == "history":
        render_history(report)
    else:
        render(report)


if __name__ == "__main__":
    main()
