"""Audit a completed individual Swiss using FIDE C.07 (March 2026)."""
import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from itertools import groupby
from pathlib import Path
from typing import Optional

RULESET = "FIDE C.07 2026-03-01 / individual Swiss / standard points / uncut"
FIELDS = {"round", "white", "black", "result"}
# Half-point units give integer BH sums and quarter-point SB products.
PLAYED = {"1-0": (2, 0), "1/2-1/2": (1, 1), "0-1": (0, 2)}
FORFEITS = {"+-": (2, 0), "-+": (0, 2), "--": (0, 0)}
BYES = {"PAB": 2, "FPB": 2, "HPB": 1, "ZPB": 0}
REQUESTED = {"HPB", "ZPB"}


class InputError(ValueError):
    pass


@dataclass(frozen=True)
class Entry:
    opponent: str
    result: str
    units: int
    color: Optional[str]

    @property
    def outcome(self):
        if self.result in BYES:
            return {"PAB": "pairing bye", "FPB": "full-point bye",
                    "HPB": "half-point bye", "ZPB": "zero-point bye"}[self.result]
        if self.result in FORFEITS:
            return "forfeit win" if self.units else "forfeit loss"
        return ("loss", "draw", "win")[self.units]

    @property
    def voluntary(self):
        return self.result in REQUESTED or (self.result in FORFEITS and self.units == 0)


def player_id(value):
    if not isinstance(value, str) or not value.strip() or not value.strip().isprintable():
        raise InputError("player ID must be nonempty printable text")
    return value.strip()


def round_number(value):
    if isinstance(value, str) and value.isascii() and value.isdigit():
        value = int(value)
    if type(value) is not int or value < 1:
        raise InputError(f"invalid round number {value!r}")
    return value


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def read_file(path, rounds):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix.lower() == ".json":
            data = json.load(stream, object_pairs_hook=unique_keys)
            if not isinstance(data, dict) or set(data) != {"rounds", "players", "games"}:
                raise InputError("JSON must contain exactly rounds, players and games")
            count = round_number(data["rounds"])
            if rounds is not None and count != rounds:
                raise InputError("--rounds conflicts with JSON schedule")
            if not isinstance(data["players"], list) or not data["players"]:
                raise InputError("players must be a nonempty array")
            roster = [player_id(p) for p in data["players"]]
            if len(roster) != len(set(roster)):
                raise InputError("duplicate player in roster")
            if not isinstance(data["games"], list):
                raise InputError("games must be an array")
            return count, set(roster), data["games"]
        if path.suffix.lower() == ".csv":
            if rounds is None:
                raise InputError("CSV needs --rounds N (scheduled tournament length)")
            reader = csv.DictReader(stream, strict=True)
            if len(reader.fieldnames or []) != 4 or set(reader.fieldnames) != FIELDS:
                raise InputError("CSV header must have round,white,black,result once each")
            return round_number(rounds), None, list(reader)
    raise InputError("use a .json or .csv input file")


def parse_row(row, count):
    if not isinstance(row, dict) or set(row) != FIELDS:
        raise InputError("expected exactly round, white, black and result")
    number = round_number(row["round"])
    if number > count:
        raise InputError(f"round {number} exceeds scheduled {count}")
    white = player_id(row["white"])
    result = row["result"]
    if not isinstance(result, str):
        raise InputError("result must be a string")
    result = result.strip()
    if result in BYES:
        if row["black"] != "":
            raise InputError("a bye requires an empty black field")
        return number, [(white, Entry("", result, BYES[result], None))]
    if result not in PLAYED and result not in FORFEITS:
        raise InputError(f"unknown result {result!r}")
    black = player_id(row["black"])
    if white == black:
        raise InputError("self-pairing")
    w, b = PLAYED[result] if result in PLAYED else FORFEITS[result]
    return number, [(white, Entry(black, result, w, "white")), (black, Entry(white, result, b, "black"))]


def build_cards(count, roster, rows):
    cards = defaultdict(dict)
    for index, row in enumerate(rows, 1):
        try:
            number, entries = parse_row(row, count)
            for player, entry in entries:
                if roster is not None and player not in roster:
                    raise InputError(f"unknown player {player!r}")
                if number in cards[player]:
                    raise InputError(f"{player!r} already entered for round {number}")
                cards[player][number] = entry
        except InputError as exc:
            raise InputError(f"record {index}: {exc}") from exc
    players = set(cards) if roster is None else roster
    if not players:
        raise InputError("empty tournament")
    for player in sorted(players):
        if len(cards[player]) != count:
            missing = next(r for r in range(1, count + 1) if r not in cards[player])
            raise InputError(f"{player!r} missing round {missing}; enter a result or explicit bye")
    return cards


def audit(count, cards, order):
    raw = {p: sum(e.units for e in card.values()) for p, card in cards.items()}
    adjusted = {}
    adjustments = {}
    for p, card in cards.items():
        last_available = max((n for n, e in card.items() if not e.voluntary), default=0)
        adjustments[p] = sorted(n for n, e in card.items()
                                if n > last_available and e.result == "ZPB")
        adjusted[p] = raw[p] + len(adjustments[p])
    players = []
    for player, card in cards.items():
        bh = sb = 0
        rounds = []
        for n, e in sorted(card.items()):
            cap = None
            if e.result in PLAYED:
                basis = "played / adjusted opponent"
                units = adjusted[e.opponent]
            else:
                if e.result in FORFEITS:
                    basis = "16.4.1 / dummy capped at adjusted opponent"
                    cap = adjusted[e.opponent]
                else:
                    basis = "16.4.2 / dummy capped at half the rounds"
                    cap = count
                units = min(raw[player], cap)
            product = e.units * units
            bh += units
            sb += product
            rounds.append(dict(round=n, opponent=e.opponent or None, result=e.result,
                               earned=e.units / 2, basis=basis, color=e.color, outcome=e.outcome,
                               opponent_points=raw[e.opponent] / 2 if e.opponent else None,
                               opponent_adjusted=adjusted[e.opponent] / 2 if e.opponent else None,
                               cap=cap / 2 if cap is not None else None, BH=units / 2, SB=product / 4))
        players.append(dict(player=player, points=raw[player] / 2, adjusted=adjusted[player] / 2,
                            adjusted_zero_bye_rounds=adjustments[player], BH=bh / 2, SB=sb / 4,
                            rounds=rounds))
    columns = ["points", *order]
    def scores(p):
        return tuple(p[c] for c in columns)
    players.sort(key=lambda p: (tuple(-v for v in scores(p)), p["player"]))
    prev = None
    for number, p in enumerate(players, 1):
        if prev is None or scores(p) != scores(prev):
            p["rank"] = number
        else:
            p["rank"] = prev["rank"]
        prev = p
    groups = []
    for points, it in groupby(players, key=lambda p: p["points"]):
        group = list(it)
        if len(group) > 1:
            steps = []
            for upper, lower in zip(group, group[1:]):
                reason = next((k for k in order if upper[k] != lower[k]), None)
                steps.append(dict(upper=upper["player"], lower=lower["player"], decided_by=reason))
            groups.append(dict(points=points, players=[p["player"] for p in group], comparisons=steps))
    return dict(rules=RULESET, scheduled_rounds=count, order=columns, standings=players,
                tied_on_points=groups)


def read_published(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        header = reader.fieldnames or []
        fields = [f for f in header if f != "player"]
        if ("player" not in header or not fields or len(header) != len(set(header))
                or set(fields) - {"rank", "points", "BH", "SB"}):
            raise InputError("published CSV requires player and one or more of rank,points,BH,SB")
        published = {}
        for row in reader:
            try:
                if None in row:
                    raise InputError("too many fields")
                player = player_id(row["player"])
                if player in published:
                    raise InputError(f"duplicate player {player!r}")
                values = {}
                for field in fields:
                    value = (row[field] or "").strip()
                    if not re.fullmatch(r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)", value):
                        raise InputError(f"invalid {field} value {value!r}")
                    number = Decimal(value)
                    if field == "rank" and (number < 1 or number != number.to_integral_value()):
                        raise InputError("rank must be a positive integer")
                    values[field] = number
                published[player] = values
            except InputError as exc:
                raise InputError(f"published CSV line {reader.line_num}: {exc}") from exc
    if not published:
        raise InputError("published CSV contains no player rows")
    return fields, published


def explain_value(player, field, order):
    if field == "rank":
        values = ", ".join(f"{key}={player[key]:g}" for key in order)
        return f"{' > '.join(order)}; {values}; unresolved ties share rank"
    terms = []
    for game in player["rounds"]:
        if field == "SB":
            term = f"{game['earned']:g} × {game['BH']:g}"
        else:
            term = f"{game['earned' if field == 'points' else 'BH']:g}"
        terms.append(f"R{game['round']}={term}")
    return " + ".join(terms)


def compare(report, path):
    fields, published = read_published(path)
    actual = {p["player"]: p for p in report["standings"]}
    differences = []
    common = sorted(actual.keys() & published.keys())
    for player in common:
        standing = actual[player]
        for field in fields:
            expected = published[player][field]
            if expected != standing[field]:
                differences.append(dict(player=player, field=field, published=str(expected),
                                        calculated=standing[field],
                                        explanation=explain_value(standing, field, report["order"])))
    return dict(fields=fields, compared_players=len(common),
                matched_cells=len(common) * len(fields) - len(differences),
                mismatched_cells=len(differences), differences=differences,
                missing_from_ledger=sorted(published.keys() - actual.keys()),
                missing_from_published=sorted(actual.keys() - published.keys()))


def display_comparison(comparison):
    print(f"Published table: {comparison['compared_players']} players compared, "
          f"{comparison['matched_cells']} cells match, {comparison['mismatched_cells']} differ")
    for key, label in [("missing_from_ledger", "missing from ledger"),
                       ("missing_from_published", "missing from published table")]:
        if comparison[key]:
            print(f"{label}: {', '.join(comparison[key])}")
    for diff in comparison["differences"]:
        print(f"{diff['player']} {diff['field']}: published {diff['published']}, "
              f"calculated {diff['calculated']:g}  ({diff['explanation']})")


def display(report, detail):
    print(report["rules"])
    print("Order:", " > ".join(report["order"]))
    print("Rank\tPlayer\tPts\tBH\tSB")
    for p in report["standings"]:
        print(f"{p['rank']}\t{p['player']}\t{p['points']:g}\t{p['BH']:g}\t{p['SB']:g}")
    for group in report["tied_on_points"]:
        print(f"Group {group['points']:g}:")
        for c in group["comparisons"]:
            print(f"  {c['upper']} / {c['lower']}  {c['decided_by'] or 'unresolved'}")
    for p in report["standings"]:
        if detail != p["player"]:
            continue
        print(f"\n{detail}: score {p['points']:g}; adjusted for opponents {p['adjusted']:g}; "
              f"zero byes adjusted in rounds {p['adjusted_zero_bye_rounds']}")
        for r in p["rounds"]:
            print(f"R{r['round']} vs {r['opponent'] or '(bye)'}  {r['color'] or 'no color'} / {r['outcome']}  "
                  f"ledger={r['result']}  {r['basis']}  "
                  f"cap={r['cap']}  BH={r['BH']:g}  SB={r['earned']:g} × {r['BH']:g} = {r['SB']:g}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="JSON tournament or CSV game ledger")
    parser.add_argument("--rounds", type=int, help="scheduled rounds, required for CSV")
    parser.add_argument("--order", choices=["BH,SB", "SB,BH", "BH", "SB"], default="BH,SB")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--detail", metavar="ID", help="show one scorecard after standings")
    output.add_argument("--json", action="store_true", help="emit complete audit report")
    parser.add_argument("--compare", type=Path, metavar="TABLE.csv",
                        help="check published points, BH, SB or rank; exit 1 for differences")
    args = parser.parse_args(argv)
    try:
        n, roster, rows = read_file(args.path, args.rounds)
        cards = build_cards(n, roster, rows)
        if args.detail is not None and args.detail not in cards:
            raise InputError(f"unknown detail player {args.detail!r}")
        report = audit(n, cards, args.order.split(","))
        if args.compare:
            report["comparison"] = compare(report, args.compare)
    except (OSError, ValueError, csv.Error, RecursionError) as exc:
        parser.exit(2, f"score-tie: {exc}\n")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        display(report, args.detail)
        if args.compare:
            display_comparison(report["comparison"])
    if args.compare:
        c = report["comparison"]
        if c["differences"] or c["missing_from_ledger"] or c["missing_from_published"]:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
