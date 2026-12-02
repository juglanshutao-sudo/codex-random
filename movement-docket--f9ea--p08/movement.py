#!/usr/bin/env python3
"""Audit one duplicate bridge pairs session or print pair movement cards."""
import argparse
from collections import defaultdict
import csv
import json
import sys

from comparison import compare, compare_text
from schedule_io import compact, InputError, plan, schedule


def audit(rules, rows):
    findings = []
    routes = {p: [] for p in rules.pairs}
    by_table, by_seat = defaultdict(list), defaultdict(list)
    usage, exposure, meetings = defaultdict(list), defaultdict(list), defaultdict(list)
    sat = defaultdict(set)
    actual_sitouts = set()

    def add(code, *, info=False, boards=None, rows=(), **fields):
        finding = dict(code=code, level="info" if info else "error", **fields)
        if boards is not None:
            finding["boards"] = sorted(boards)
        finding["sites"] = [row.site() for row in rows]
        findings.append(finding)

    for row in rows:
        by_table[row.round, row.table].append(row)
        if row.playing:
            meetings[tuple(sorted((row.ns, row.ew)))].append(row)
            for board in row.boards:
                usage[row.round, row.copy, board].append(row)
        for seat, pair, opponent in (("NS", row.ns, row.ew), ("EW", row.ew, row.ns)):
            if not pair:
                continue
            by_seat[row.round, pair].append(row)
            routes[pair].append(dict(pair=pair, round=row.round, table=row.table, seat=seat,
                                     opponent=opponent, boards=compact(row.boards), copy=row.copy,
                                     status="play" if row.playing else "sitout"))
            if row.playing:
                for board in row.boards:
                    exposure[pair, board].append(row)
            else:
                point = (row.round, pair)
                actual_sitouts.add(point)
                allowed = point in rules.sitouts
                if allowed:
                    sat[pair].update(row.boards)
                add("sitout" if allowed else "unexpected-sitout", info=allowed, pair=pair, rows=[row], boards=row.boards)

    summaries = []
    for rnd in range(1, rules.rounds + 1):
        active, idle = 0, 0
        for table in rules.tables:
            matches = by_table[rnd, table]
            if len(matches) != 1:
                add("table-collision" if matches else "missing-table", round=rnd, table=table, rows=matches)
            active += sum(row.playing for row in matches)
            idle += sum(not row.playing for row in matches)
        for pair in rules.pairs:
            seats = by_seat[rnd, pair]
            if len(seats) != 1:
                add("pair-collision" if seats else "missing-pair", round=rnd, pair=pair, rows=seats)
        summaries.append(dict(round=rnd, playing_tables=active, sitout_tables=idle))
    for rnd, pair in sorted(rules.sitouts - actual_sitouts):
        add("missing-sitout", round=rnd, pair=pair, rows=by_seat[rnd, pair])

    # Coalesce board-by-board tests only when every incident has the same witnesses.
    clashes = defaultdict(set)
    for (rnd, copy, board), sites in usage.items():
        if len(sites) > 1:
            tables = {s.table for s in sites}
            relay = len(tables) == len(sites) and tables <= rules.relays.get((rnd, copy, board), frozenset())
            clashes[relay, copy, tuple(sites)].add(board)
    notices = defaultdict(list)
    for (relay, copy, sites), boards in clashes.items():
        if relay:
            for site in sites:
                others = ", ".join(s.table for s in sites if s != site)
                notices[site.round, site.table].append(f"Share {compact(boards)} with table(s) {others}")
        add("relay" if relay else "board-collision", info=relay, copy=copy, rows=sites, boards=boards)

    for route in routes.values():
        for card in route:
            card["sharing"] = " / ".join(notices[card["round"], card["table"]])
    repeats, seen = defaultdict(set), defaultdict(set)
    for (pair, board), sites in exposure.items():
        seen[pair].add(board)
        if len(sites) > 1:
            repeats[pair, tuple(sites)].add(board)
    for (pair, sites), boards in repeats.items():
        add("repeat-board", pair=pair, rows=sites, boards=boards)
    for opponents, sites in meetings.items():
        rounds = {s.round for s in sites}
        if len(rounds) > 1:
            allowed = rounds <= rules.rematches.get(opponents, set())
            add("rematch" if allowed else "repeat-opponent", info=allowed, pairs=list(opponents), rows=sites)

    pairs = {}
    for pair in rules.pairs:
        expected = rules.targets[pair]
        missing = expected - seen[pair] - sat[pair]
        extra = seen[pair] - expected
        if missing:
            add("missed-board", pair=pair, boards=missing)
        if extra:
            add("outside-target", pair=pair, boards=extra)
        pairs[pair] = dict(seen=sorted(seen[pair]), sitout_boards=sorted(sat[pair]), missing=sorted(missing))
    return dict(name=rules.name, errors=sum(f["level"] == "error" for f in findings),
                findings=findings, rounds=summaries, pairs=pairs,
                copy_inventory="checked" if rules.copies is not None else "unchecked"), routes


def audit_text(report):
    print(f"{report['name']} | {report['errors']} error(s)")
    if report["copy_inventory"] == "unchecked":
        print("Physical copy labels unchecked (no copies inventory in manifest).")
    for f in report["findings"]:
        details = [f"{k}={compact(v) if k == 'boards' else v}" for k, v in f.items()
                   if k not in ("code", "level", "sites")]
        sites = [f"R{s['round']} T{s['table']} (line {s['line']})" for s in f["sites"]]
        print(f"{f['level'].upper():5} {f['code']:18}", *details, " / ".join(sites))
    for rnd in report["rounds"]:
        print(f"Round {rnd['round']} | {rnd['playing_tables']} playing / {rnd['sitout_tables']} half tables")
    for pair, data in report["pairs"].items():
        print(f"Pair {pair} | played {len(data['seen'])} | sitout {compact(data['sitout_boards']) or '—'}"
              f" | missed {compact(data['missing']) or '—'}")


def cards(name, routes, fmt):
    if fmt == "csv":
        writer = csv.DictWriter(sys.stdout, fieldnames=["pair", "round", "table", "seat", "opponent", "boards", "copy", "status", "sharing"])
        writer.writeheader()
        for route in routes.values():
            writer.writerows(route)
        return
    for index, (pair, route) in enumerate(routes.items()):
        if index:
            print("\f", end="")
        print(f"{name}\nPAIR {pair}  |  MOVEMENT CARD\n")
        for row in route:
            opponent = f"vs {row['opponent']}" if row["opponent"] else "SIT OUT"
            sharing = f"   {row['sharing']}" if row["sharing"] else ""
            print(f"Round {row['round']:>2}   Table {row['table']} {row['seat']}   {opponent}"
                  f"   {'Boards' if row['opponent'] else 'Skip'} {row['boards']}   [{row['copy']}]{sharing}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd, description in [("audit", "check assignments and coverage"), ("cards", "print player movement cards")]:
        command = sub.add_parser(cmd, help=description)
        command.add_argument("plan", help="session manifest (JSON)")
        command.add_argument("schedule", help="seating and board assignments (CSV)")
        command.add_argument("--format", choices=["text", "json" if cmd == "audit" else "csv"], default="text")
        if cmd == "cards":
            command.add_argument("--pair", help="export one pair ID (default: all)")
    comp = sub.add_parser("compare", help="compare a checked guide with recorded table assignments")
    comp.add_argument("plan", help="session manifest (JSON)")
    comp.add_argument("reference", help="approved movement (CSV)")
    comp.add_argument("schedule", help="observed movement (CSV)")
    comp.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()
    try:
        rules = plan(args.plan)
        rows = schedule(args.schedule, rules)
        if args.command == "cards" and args.pair is not None and args.pair not in rules.pairs:
            raise InputError(f"unknown pair {args.pair!r}")
        report, routes = audit(rules, rows)
        if args.command == "compare":
            reference = schedule(args.reference, rules)
            guide_report, _ = audit(rules, reference)
            if guide_report["errors"]:
                raise InputError(f"reference guide has {guide_report['errors']} errors; run audit on the reference")
            comparison = compare(rules, reference, rows, report)
            if args.format == "json":
                print(json.dumps(comparison, indent=2, ensure_ascii=False))
            else:
                compare_text(comparison)
                audit_text(report)
            return int(bool(comparison["changes"] or report["errors"]))
        if args.command == "audit":
            if args.format == "json":
                print(json.dumps(report, indent=2, ensure_ascii=False))
            else:
                audit_text(report)
        elif report["errors"]:
            print(f"Cards withheld: {report['errors']} movement error(s). Run audit for details.", file=sys.stderr)
        else:
            cards(rules.name, {args.pair: routes[args.pair]} if args.pair else routes, args.format)
        return int(bool(report["errors"]))
    except (OSError, UnicodeError, ValueError, csv.Error) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
