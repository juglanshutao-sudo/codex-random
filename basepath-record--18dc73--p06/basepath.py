#!/usr/bin/env python3
"""Audit the supported subset of Retrosheet play records, one half-inning at a time."""
import argparse
import csv
import json
import re
import sys
from pathlib import Path


class Unresolved(ValueError):
    """An event cannot be established from the declared grammar and current state."""


BASES = "123"
RANK = {"B": 0, "1": 1, "2": 2, "3": 3, "H": 4}
# These modifiers describe contact, location or pitch, not additional outs.
LOCATION = re.compile(r"(?:[GFLP](?:[1-9]+[DLSMFWX]*)?|FL|C|S|BG[1-9]*|SF|SH)")
ADVANCE = re.compile(r"([B123])([-X])([123H])((?:\((?:[1-9]+|RBI|NR|UR|TUR)\))*)")


def transition(before, outs, batter, event):
    """Propose every destination using the old runner IDs, then commit them together."""
    if outs >= 3:
        raise Unresolved("play after third out in the same half")
    if batter in before.values():
        raise Unresolved("batter is already on base")
    parts = event.split(".")
    if len(parts) > 2:
        raise Unresolved("more than one advance section")
    basic, *mods = parts[0].split("/")
    if any(not LOCATION.fullmatch(m) for m in mods):
        raise Unresolved(f"unknown or outcome-changing modifier in {parts[0]!r}")

    moving = {}
    holding = dict(before)
    identities = dict(before, B=batter)
    def place(source, dest, why):
        if source not in identities:
            raise Unresolved(f"runner {source} is absent")
        moving[source] = (dest, why)

    if re.fullmatch(r"(S|D|T)[1-9]?|DGR", basic):
        destination = {"S": "1", "D": "2", "T": "3"}[basic[0]]
        place("B", destination, basic)
    elif re.fullmatch(r"HR?[1-9]?", basic):
        for source in identities:
            place(source, "H", basic)
    elif basic in {"W", "IW", "I", "HP"}:
        place("B", "1", basic)
        for i, base in enumerate(BASES):
            if base not in before:
                break
            place(base, "23H"[i], basic + " forced")
    elif re.fullmatch(r"K[1-9]*|[1-9]+", basic):
        place("B", "out", basic)
    elif re.fullmatch(r"K\+SB[23H]", basic):
        place("B", "out", "K")
        dest = basic[-1]
        place("123"["23H".index(dest)], dest, "SB" + dest)
    elif re.fullmatch(r"SB[23H]|CS[23H]\([1-9]+\)|PO[123]\([1-9]+\)", basic):
        if basic.startswith("PO"):
            place(basic[2], "out", basic)
        else:
            dest = basic[2]
            place("123"["23H".index(dest)], dest if basic.startswith("SB") else "out", basic)
    elif basic in {"WP", "PB", "BK", "DI", "OA"}:
        if len(parts) == 1:
            raise Unresolved(f"{basic} requires an explicit advance in this subset")
    elif basic == "NP":
        if len(parts) != 1 or mods:
            raise Unresolved("unexpected details on NP")
    else:
        raise Unresolved(f"unsupported basic event {basic!r}")

    explicit = set()
    if len(parts) == 2:
        for token in parts[1].split(";"):
            match = ADVANCE.fullmatch(token)
            if not match:
                raise Unresolved(f"unsupported advance {token!r}")
            source, mark, dest, _ = match.groups()
            if source in explicit or RANK[dest] < RANK[source]:
                raise Unresolved(f"duplicate or backwards advance {token!r}")
            if source == "B" and "B" not in moving:
                raise Unresolved("non-batter event includes a batter advance")
            if basic == "NP":
                raise Unresolved("NP cannot move runners")
            explicit.add(source)
            place(source, "out" if mark == "X" else dest, token)

    # A trailing safe runner cannot finish beyond a preceding safe runner.
    # Several runners can reach home on the same play in their original order.
    furthest = -1
    for source in ("B", *BASES):
        if source not in identities:
            continue
        dest = moving.get(source, (source, ""))[0]
        if dest == "out":
            continue
        if RANK[dest] < furthest:
            raise Unresolved(f"a trailing runner passes the runner from {source}")
        furthest = RANK[dest]

    for source in moving:
        holding.pop(source, None)
    scored, movements = [], []
    new_outs = outs
    for source, (dest, why) in moving.items():
        player = identities[source]
        movements.append({"from": source, "to": dest, "runner": player, "basis": why})
        if dest == "out":
            new_outs += 1
        elif dest == "H":
            scored.append(player)
        elif dest in holding:
            raise Unresolved(f"two runners occupy base {dest}")
        else:
            holding[dest] = player
    if new_outs > 3:
        raise Unresolved("more than three outs")
    if new_outs == 3 and scored:
        raise Unresolved("a run with the third out requires a timing or force ruling")
    return ({} if new_outs == 3 else holding), new_outs, scored, movements


def state(bases, outs):
    return {"outs": outs, "bases": {b: bases[b] for b in BASES if b in bases}}


def replay(stream):
    games = []
    game = half = None
    halves = set()
    lineup = {}
    pending = []
    reader = csv.reader(stream, strict=True)
    next_line = 1
    for record in reader:
        line, next_line = next_line, reader.line_num + 1
        if not record:
            continue
        kind, *args = record
        if kind == "id":
            if len(args) != 1 or not args[0]:
                raise ValueError(f"line {line}: invalid game ID")
            if pending:
                raise ValueError(f"line {line}: pending adjustment at game boundary")
            game = {"game": args[0], "events": [], "halves": [], "runs": []}
            games.append(game)
            half, halves, lineup = None, set(), {}
            continue
        if game is None:
            raise ValueError(f"line {line}: record before game ID")
        if kind in {"start", "sub"}:
            if len(args) != 5:
                raise ValueError(f"line {line}: malformed {kind}")
            player, _, side, slot, pos = args
            old = lineup.get((side, slot))
            lineup[side, slot] = player
            if kind == "sub" and pos == "12":
                pending.append(("pinch", line, (side, old, player)))
            continue
        if kind == "radj":
            pending.append(("placed", line, args))
            continue
        if kind in {"version", "info", "data", "com", "badj", "padj", "ladj", "presadj"}:
            continue
        if kind != "play":
            pending.append(("unknown", line, kind))
            continue
        if len(args) != 6:
            raise ValueError(f"line {line}: play needs six fields")
        inning, side, batter, _, _, event = args
        if not inning.isascii() or not inning.isdigit() or int(inning) < 1 or side not in {"0", "1"} or not batter:
            raise ValueError(f"line {line}: invalid inning, batting side or batter")
        key = (int(inning), int(side))
        fresh = key not in halves
        if fresh:
            half = {"inning": key[0], "side": key[1], "status": "open", "runs_before_cut": 0}
            game["halves"].append(half)
            halves.add(key)
            bases, outs = {}, 0
        elif (half["inning"], half["side"]) != key:
            raise ValueError(f"line {line}: earlier half appears again")
        result = {"line": line, "inning": key[0], "side": key[1], "batter": batter, "event": event}
        game["events"].append(result)
        if half["status"] == "unresolved":
            result.update(status="skipped", blocked_at=half["cut_line"])
            pending.clear()
            continue
        try:
            adjustments = []
            entries = []
            for typ, origin, details in pending:
                if typ == "placed" and fresh and len(details) == 2:
                    player, base = details
                    if base not in list(BASES) or base in bases or not player or player in bases.values():
                        raise Unresolved(f"invalid placed runner at line {origin}")
                    bases[base] = player
                    entries.append(dict(line=origin, runner=player, source="placed", base=base))
                elif typ == "pinch":
                    team, outgoing, player = details
                    match = [b for b, runner in bases.items() if runner == outgoing]
                    if team != side or len(match) != 1 or player in bases.values():
                        raise Unresolved(f"cannot identify pinch-runner replacement at line {origin}")
                    bases[match[0]] = player
                    entries.append(dict(line=origin, runner=player, source=outgoing, base=match[0]))
                else:
                    raise Unresolved(f"unsupported adjustment {details!r} at line {origin}")
                adjustments.append(origin)
            if adjustments:
                result["adjustment_lines"] = adjustments
                result["runner_entries"] = entries
            result["before"] = state(bases, outs)
            bases, outs, scored, moves = transition(bases, outs, batter, event)
            result.update(status="ok", after=state(bases, outs), scored=scored, moves=moves)
            for runner in scored:
                game["runs"].append({"inning": key[0], "side": key[1], "runner": runner,
                                     "line": line, "event": event})
            half["runs_before_cut"] += len(scored)
            if outs == 3:
                half["status"] = "three_outs"
        except Unresolved as err:
            result.update(status="cut", reason=str(err))
            half.update(status="unresolved", cut_line=line, reason=str(err))
        pending.clear()
    if pending:
        raise ValueError("unapplied adjustment at end of input")
    if not games:
        raise ValueError("no games found")
    for item in games:
        item["observed_runs"] = [sum(r["side"] == s for r in item["runs"]) for s in (0, 1)]
        item["cut_halves"] = sum(h["status"] == "unresolved" for h in item["halves"])
    return games


SCORE_FIELDS = ["game", "inning", "side", "scorer", "score_line", "step", "line", "runner", "from", "to", "basis"]


def scoring_rows(games):
    """Emit the source steps that carried each confirmed run across the plate."""
    for game in games:
        trails = {}
        half = None
        for event in game["events"]:
            key = (event["inning"], event["side"])
            if key != half:
                half, trails = key, {}
            if event["status"] != "ok":
                continue
            for entry in event.get("runner_entries", []):
                base = entry["base"]
                trail = trails.setdefault(base, [])
                trail.append((entry["line"], entry["runner"], entry["source"], base, "runner adjustment"))
            new_trails = trails.copy()
            for move in event["moves"]:
                new_trails.pop(move["from"], None)
            for move in event["moves"]:
                src, dest = move["from"], move["to"]
                history = list(trails.get(src, []))
                history.append((event["line"], move["runner"], src, dest, move["basis"]))
                if dest == "H":
                    for step, detail in enumerate(history, 1):
                        values = (game["game"], *key, move["runner"], event["line"], step, *detail)
                        yield dict(zip(SCORE_FIELDS, values))
                elif dest != "out":
                    new_trails[dest] = history
            trails = new_trails


def short(s):
    return f'{s["outs"]} out, ' + " ".join(s["bases"].get(b, "-") for b in BASES)


def print_text(games):
    for g in games:
        print(f'{g["game"]} | observed runs (visitor/home): {g["observed_runs"]} | cut halves: {g["cut_halves"]}')
        for e in g["events"]:
            label = f'L{e["line"]} {e["inning"]}{"V" if e["side"] == 0 else "H"} {e["event"]}'
            if e["status"] == "ok":
                runs = ", ".join(e["scored"])
                print(f'{label}: {short(e["before"])} -> {short(e["after"])}' + (f' | RUN {runs}' if runs else ''))
            elif e["status"] == "cut":
                print(f'{label}: CUT {e["reason"]}')
            else:
                print(f'{label}: SKIPPED after L{e["blocked_at"]}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="Retrosheet event file")
    formats = parser.add_mutually_exclusive_group()
    formats.add_argument("--scoring-csv", action="store_true", help="one source movement per step of each confirmed scoring run")
    formats.add_argument("--json", action="store_true", help="emit half summaries, movements, runs and cuts")
    parser.add_argument("--game", help="display one game ID")
    parser.add_argument("--strict", action="store_true", help="exit 1 if a selected half has a cut")
    args = parser.parse_args()
    try:
        with args.file.open(encoding="latin1", newline="") as stream:
            games = replay(stream)
        if args.game:
            games = [g for g in games if g["game"] == args.game]
            if not games:
                raise ValueError(f"game {args.game!r} not present")
        if args.scoring_csv:
            writer = csv.DictWriter(sys.stdout, fieldnames=SCORE_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(scoring_rows(games))
        elif args.json:
            print(json.dumps(games, ensure_ascii=False, indent=2))
        else:
            print_text(games)
        return int(args.strict and any(g["cut_halves"] for g in games))
    except (ValueError, OSError, csv.Error) as err:
        parser.exit(2, f"basepath: {err}\n")


if __name__ == "__main__":
    sys.exit(main())
