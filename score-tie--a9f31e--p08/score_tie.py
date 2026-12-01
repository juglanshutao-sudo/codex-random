"""Audit a completed individual Swiss using FIDE C.07 (March 2026)."""
import argparse
import csv
import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path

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
        return number, [(white, Entry("", result, BYES[result]))]
    if result not in PLAYED and result not in FORFEITS:
        raise InputError(f"unknown result {result!r}")
    black = player_id(row["black"])
    if white == black:
        raise InputError("self-pairing")
    w, b = PLAYED[result] if result in PLAYED else FORFEITS[result]
    return number, [(white, Entry(black, result, w)), (black, Entry(white, result, b))]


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
                               earned=e.units / 2, basis=basis,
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
            print(f"R{r['round']} vs {r['opponent'] or '(bye)'}  {r['result']}  {r['basis']}  "
                  f"cap={r['cap']}  BH={r['BH']:g}  SB={r['earned']:g} × {r['BH']:g} = {r['SB']:g}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="JSON tournament or CSV game ledger")
    parser.add_argument("--rounds", type=int, help="scheduled rounds, required for CSV")
    parser.add_argument("--order", choices=["BH,SB", "SB,BH", "BH", "SB"], default="BH,SB")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--detail", metavar="ID", help="show one scorecard after standings")
    output.add_argument("--json", action="store_true", help="emit complete audit report")
    args = parser.parse_args(argv)
    try:
        n, roster, rows = read_file(args.path, args.rounds)
        cards = build_cards(n, roster, rows)
        if args.detail is not None and args.detail not in cards:
            raise InputError(f"unknown detail player {args.detail!r}")
        report = audit(n, cards, args.order.split(","))
    except (OSError, ValueError, csv.Error, RecursionError) as exc:
        parser.exit(2, f"score-tie: {exc}\n")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        display(report, args.detail)
    return 0


if __name__ == "__main__":
    sys.exit(main())
