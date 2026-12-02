"""Build an auditable section recap from an independent movement and score slips."""
import argparse
import csv
import hashlib
import io
import json
import os
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
import re
import sys
import tempfile

from corrections import correction_report, render_corrections
from scoring import comparisons, contract_parts


POSITION = ("session", "round", "table", "board")
PLAN = POSITION + ("vul", "ns", "ew")
SCORES = POSITION + ("contract", "declarer", "tricks")


def read_sheet(path, fields):
    data = path.read_bytes()
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, None)
    if header is None or sorted(header) != sorted(fields):
        raise ValueError(f"{path}: expected each column once: {','.join(fields)}")
    result = []
    for values in reader:
        if len(values) != len(header):
            raise ValueError(f"{path}:{reader.line_num}: expected {len(header)} fields")
        result.append((reader.line_num, dict(zip(header, (s.strip() for s in values)))))
    if not result:
        raise ValueError(f"{path}: empty sheet")
    return result, hashlib.sha256(data).hexdigest()


def identifier(value):
    if not re.fullmatch(r"[\w][\w.-]{0,63}", value):
        raise ValueError("session and pair IDs require 1–64 letters, digits, '_', '.' or '-' with a word character first")
    return value


def position(row):
    key = [identifier(row["session"])]
    for name in POSITION[1:]:
        if not re.fullmatch(r"[1-9][0-9]{0,5}", row[name]):
            raise ValueError(f"{name} must be a positive integer (1..999999, no leading zero)")
        key.append(int(row[name]))
    return tuple(key)


def movement(sheet, path):
    expected = {}
    vulnerabilities, tables, seats = {}, {}, {}
    dealt = set()
    for line, row in sheet:
        try:
            key = position(row)
            session, rnd, table, board = key
            if key in expected:
                raise ValueError("duplicate scheduled position")
            ns, ew = (identifier(row[side]) for side in ("ns", "ew"))
            vul = row["vul"].upper()
            if vul not in ("NONE", "NS", "EW", "BOTH"):
                raise ValueError("vul must be NONE, NS, EW or BOTH")
            if vulnerabilities.setdefault((session, board), vul) != vul:
                raise ValueError("conflicting vulnerability for one board")
            if tables.setdefault((session, rnd, table), (ns, ew)) != (ns, ew):
                raise ValueError("opponents changed at the same table during a round")
            for side, pair in (("NS", ns), ("EW", ew)):
                if seats.setdefault((session, rnd, side, pair), table) != table:
                    raise ValueError(f"{side} {pair} sits at two tables in this round")
                identity = (session, board, side, pair)
                if identity in dealt:
                    raise ValueError(f"{side} {pair} scheduled twice on board {board}")
                dealt.add(identity)
            expected[key] = dict(zip(POSITION, key), ns=ns, ew=ew, vul=vul, plan_line=line)
        except ValueError as error:
            raise ValueError(f"{path}:{line}: {error}") from error
    return expected


def evaluate(expected, sheet, path):
    seen = set()
    for line, row in sheet:
        try:
            key = position(row)
            if key not in expected:
                raise ValueError(f"unscheduled result {key}")
            if key in seen:
                raise ValueError(f"duplicate result {key}")
            seen.add(key)
            entry = expected[key]
            contract, seat = row["contract"].upper(), row["declarer"].upper()
            tricks = row["tricks"]
            if contract in ("PASS", "NP"):
                if seat or tricks:
                    raise ValueError(f"{contract} requires empty declarer and tricks")
                score = {"ns_raw": 0 if contract == "PASS" else None}
                count = None
            else:
                if not re.fullmatch(r"(?:[0-9]|1[0-3])", tricks):
                    raise ValueError("tricks must be total tricks taken (0..13)")
                count = int(tricks)
                score = contract_parts(contract, seat, count, entry["vul"])
            entry.update(score_line=line, contract=contract, declarer=seat or None,
                         tricks=count, **score)
        except ValueError as error:
            raise ValueError(f"{path}:{line}: {error}") from error
    missing = sorted(expected.keys() - seen)
    if missing:
        raise ValueError(f"{path}: missing {len(missing)} scheduled result(s); first is {missing[0]}")


def matchpoint(rows):
    ordered = sorted(r["ns_raw"] for r in rows if r["ns_raw"] is not None)
    for r in rows:
        r.update(played_tables=len(ordered), top=max(0, len(ordered) - 1),
                 lower=None, equal=None, higher=None, ns_mp=None, ew_mp=None)
        if r["ns_raw"] is None or len(ordered) < 2:
            continue
        lower, equal, higher, half_units = comparisons(ordered, r["ns_raw"])
        ns_mp = half_units / 2
        r.update(lower=lower, equal=equal, higher=higher, ns_mp=ns_mp, ew_mp=r["top"] - ns_mp)


def standings(rows, side):
    by_pair = defaultdict(list)
    for row in rows:
        by_pair[row[side]].append(row)
    summaries = []
    field_boards = {r["board"] for r in rows}
    for pair, entries in by_pair.items():
        usable = [r for r in entries if r[side + "_mp"] is not None]
        counted = sorted(r["board"] for r in usable)
        top = sum(r["top"] for r in usable)
        mp = sum(Fraction(r[side + "_mp"]) for r in usable)
        summaries.append(dict(pair=pair, counted=counted, excluded=sorted(field_boards-set(counted)),
                              mp=float(mp), top=top, percentage=round(float(100*mp/top), 4) if top else None,
                              rank=None, ratio=(mp/top) if top else None))
    # All pairs must have the same non-empty, comparable board set.
    sets = {tuple(s["counted"]) for s in summaries}
    ranked = len(sets) == 1 and all(s["top"] for s in summaries)
    if ranked:
        summaries.sort(key=lambda s: (-s["ratio"], s["pair"]))
        prev = None
        for i, summary in enumerate(summaries, 1):
            if summary["ratio"] != prev:
                rank = i
                prev = summary["ratio"]
            summary["rank"] = rank
    else:
        summaries.sort(key=lambda s: s["pair"])
    for summary in summaries:
        del summary["ratio"]
    return {"status": "ranked" if ranked else "withheld",
            "reason": None if ranked else "unequal or empty comparable board sets", "pairs": summaries}


def report(plan, scores):
    plan_rows, plan_hash = read_sheet(plan, PLAN)
    score_rows, scores_hash = read_sheet(scores, SCORES)
    expected = movement(plan_rows, plan)
    evaluate(expected, score_rows, scores)
    sessions = defaultdict(lambda: defaultdict(list))
    for key, row in sorted(expected.items()):
        sessions[row["session"]][row["board"]].append(row)
    result = []
    for name, boards in sessions.items():
        rows = []
        for _, board_rows in sorted(boards.items()):
            matchpoint(board_rows)
            rows.extend(board_rows)
        result.append({"session": name, "travel": rows,
                       "ns": standings(rows, "ns"), "ew": standings(rows, "ew")})
    return {"format": "board-traveller/1", "plan_sha256": plan_hash, "results_sha256": scores_hash,
            "mp_unit": "1 win, 0.5 tie, 0 loss", "sessions": result}


def render(doc):
    for session in doc["sessions"]:
        print(f"\nSession {session['session']}   |   board traveller")
        print("Board  Round/Table  NS : EW        Vul   Contract By Tricks   NS raw    NS/EW MP   Top")
        for r in session["travel"]:
            show = lambda k: str(r[k]) if r[k] is not None else "—"
            print(f"{r['board']:>5}  {r['round']:>3}/{r['table']:<6}  {r['ns']} : {r['ew']}  "
                  f"{r['vul']:>6}  {r['contract']:>7} {show('declarer'):>2} {show('tricks'):>4} "
                  f"{show('ns_raw'):>8}  {show('ns_mp'):>5}/{show('ew_mp'):<5} {r['top']:>3}")
        for side in ("ns", "ew"):
            table = session[side]
            print(f"\n{side.upper()} standings ({table['reason'] or table['status']})")
            print("Rank  Pair   MP / Top      %    Counted boards")
            for p in table["pairs"]:
                pc = "—" if p["percentage"] is None else f"{p['percentage']:.2f}"
                boards = ",".join(map(str, p["counted"])) or "—"
                print(f"{p['rank'] or '—':>4}  {p['pair']}  {p['mp']:>5}/{p['top']:<5} {pc:>6}    {boards}")


def export(doc, dest, inputs):
    for source in inputs:
        if dest.resolve() == source.resolve() or (dest.exists() and dest.samefile(source)):
            raise ValueError("output would overwrite an input file")
    payload = json.dumps(doc, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as temp:
        tmp_path = Path(temp.name)
    try:
        tmp_path.write_text(payload, encoding="utf-8")
        os.replace(tmp_path, dest)
    finally:
        tmp_path.unlink(missing_ok=True)


def main(args=None):
    parser = argparse.ArgumentParser(description="Duplicate pairs traveller and auditable matchpoint recap")
    sub = parser.add_subparsers(dest="command", required=True)
    score = sub.add_parser("score", help="score a complete movement and its results")
    score.add_argument("plan", type=Path)
    score.add_argument("results", type=Path)
    score.add_argument("--out", type=Path, metavar="REPORT.json", help="atomically replace an audit report")
    check = sub.add_parser("contract", help="itemize one played contract")
    check.add_argument("bid", help="e.g. 3NT, 4SX, 2DXX")
    check.add_argument("seat", choices=list("NESW"))
    check.add_argument("tricks", type=int)
    check.add_argument("vul", choices=["NONE", "NS", "EW", "BOTH"])
    compare = sub.add_parser("compare", help="trace corrections through matchpoints and ranks")
    compare.add_argument("plan", type=Path)
    compare.add_argument("before", type=Path, help="original complete results CSV")
    compare.add_argument("after", type=Path, help="corrected complete results CSV")
    compare.add_argument("--out", type=Path, metavar="CHANGES.json")
    a = parser.parse_args(args)
    try:
        if a.command == "contract":
            print(json.dumps(contract_parts(a.bid.upper(), a.seat, a.tricks, a.vul), indent=2))
        elif a.command == "compare":
            doc = correction_report(report(a.plan, a.before), report(a.plan, a.after))
            if a.out:
                export(doc, a.out, (a.plan, a.before, a.after))
            render_corrections(doc)
        else:
            doc = report(a.plan, a.results)
            if a.out:
                export(doc, a.out, (a.plan, a.results))
            render(doc)
    except (OSError, ValueError, csv.Error, RuntimeError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
