"""Exact club pairings, scorekeeping and replay. Python standard library only."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from functools import cache
import hashlib
import json
from pathlib import Path
import sys

RULE = "club-swiss/1"
FIELDS = ("rematch_boards", "bye_previous_count", "previous_meetings_sum",
          "bye_score2", "board_gap2_sum")
ZERO = (0,) * len(FIELDS)
POINTS = {"1-0": (2, 0), "0-1": (0, 2), "draw": (1, 1)}


@dataclass
class State:
    names: list
    score: dict
    met: dict
    byes: dict


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate key in JSON")
        return obj
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def digest(event):
    data = json.dumps(event, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def roster(event):
    require(isinstance(event, dict) and event.get("rules") == RULE, f"expected rules {RULE}")
    names = event.get("players")
    require(isinstance(names, list) and 2 <= len(names) <= 18, "players must list 2 to 18 IDs")
    require(all(isinstance(n, str) and n.strip() == n and n and n.isprintable() for n in names),
            "player IDs must be nonempty printable strings without outer whitespace")
    require(len(names) == len(set(names)), "duplicate player ID")
    require(isinstance(event.get("rounds"), list), "rounds must be an array")
    return State(names, dict.fromkeys(names, 0), defaultdict(list), {n: [] for n in names})


def present(state, absent):
    require(isinstance(absent, list) and all(isinstance(n, str) and n in state.score for n in absent),
            "absent must be an array of known player IDs")
    require(len(absent) == len(set(absent)), "duplicate absent player")
    active = [n for n in state.names if n not in absent]
    require(len(active) >= 2, "need at least two participants present")
    return active


def pair_key(a, b):
    return tuple(sorted((a, b)))


def apply(state, round_, number, audit_cost=False):
    """Validate a complete round before updating cumulative scores or history."""
    require(isinstance(round_, dict) and all(k in round_ for k in ("absent", "bye", "games")),
            "round must provide absent, bye, games")
    active = present(state, round_["absent"])
    bye = round_["bye"]
    if len(active) % 2:
        require(bye in active, "odd field needs exactly one present player as bye")
    else:
        require(bye is None, "even field requires bye=null")
    games = round_["games"]
    require(isinstance(games, list), "games must be an array")
    seen = {bye} if bye is not None else set()
    for game in games:
        require(isinstance(game, list) and len(game) == 3, "each game is [id1,id2,result]")
        a, b, result = game
        require(a in active and b in active and a != b, "game requires two distinct present players")
        require(a not in seen and b not in seen, "player appears twice in round")
        require(isinstance(result, str) and result in POINTS, "result must be 1-0, 0-1 or draw")
        seen.update((a, b))
    require(seen == set(active), "round has unaccounted present players")
    claimed = round_.get("issued_under", "imported")
    require(claimed in ("strict", "relaxed", "imported"), "invalid issued_under")
    solution = optimum(state, active) if claimed != "imported" or audit_cost else None
    if claimed != "imported":
        value, _, chosen = solution
        mode = "strict" if value[:2] == (0, 0) else "relaxed"
        require(claimed == mode, f"issued_under={claimed} conflicts with possible issuance ({mode})")
        expected_bye = next((a for a, b in chosen if b is None), None)
        expected_boards = {pair_key(a, b) for a, b in chosen if b is not None}
        require(bye == expected_bye and expected_boards == {pair_key(a, b) for a, b, _ in games},
                "games or bye differ from the deterministic issued pairing")
    for a, b, result in games:
        lhs, rhs = POINTS[result]
        state.score[a] += lhs
        state.score[b] += rhs
        state.met[pair_key(a, b)].append(number)
    if bye is not None:
        state.score[bye] += 2
        state.byes[bye].append(number)
    return solution


def apply_at(state, round_, number, audit_cost=False):
    try:
        return apply(state, round_, number, audit_cost)
    except ValueError as exc:
        raise ValueError(f"round {number}: {exc}") from exc


def restore(event):
    state = roster(event)
    for number, round_ in enumerate(event["rounds"], 1):
        apply_at(state, round_, number)
    return state


def edge(state, a, b):
    if b is None:
        return (0, len(state.byes[a]), 0, state.score[a], 0)
    meetings = len(state.met.get(pair_key(a, b), ()))
    return (int(meetings > 0), 0, meetings, 0, abs(state.score[a] - state.score[b]))


def optimum(state, active):
    players = active + ([None] if len(active) % 2 else [])
    size = len(players)
    edges = {(i, j): edge(state, players[i], players[j])
             for i in range(size) for j in range(i + 1, size)}

    @cache
    def solve(mask):
        if not mask:
            return ZERO, 1, None
        first_bit = mask & -mask
        i = first_bit.bit_length() - 1
        rest = mask ^ first_bit
        candidates = rest
        best, ways, chosen = None, 0, None
        while candidates:
            bit = candidates & -candidates
            j = bit.bit_length() - 1
            suffix, count, _ = solve(rest ^ bit)
            value = tuple(x + y for x, y in zip(edges[i, j], suffix))
            if best is None or value < best:
                best, ways, chosen = value, count, j
            elif value == best:
                ways += count
            candidates ^= bit
        return best, ways, chosen

    mask = (1 << size) - 1
    value, ways, _ = solve(mask)
    pairs = []
    while mask:
        i = (mask & -mask).bit_length() - 1
        j = solve(mask)[2]
        pairs.append((players[i], players[j]))
        mask ^= (1 << i) | (1 << j)
    solve.cache_clear()
    return value, ways, pairs


def table(state):
    return [{"id": n, "points": state.score[n] / 2, "bye_rounds": list(state.byes[n])}
            for n in sorted(state.names, key=lambda x: -state.score[x])]


def plan(state, number, absent, relax):
    active = present(state, absent)
    value, ways, pairs = optimum(state, active)
    strict = value[:2] == (0, 0)
    status = "strict" if strict else "relaxed" if relax else "blocked"
    boards, bye, bye_history = [], None, []
    for a, b in pairs:
        if b is None:
            bye, bye_history = a, list(state.byes[a])
        else:
            boards.append({"players": [a, b], "points_before": [state.score[a]/2, state.score[b]/2],
                           "met_in_rounds": list(state.met.get(pair_key(a, b), ())), "result": None})
    explanation = []
    if value[0]:
        explanation.append(f"在当前出席名单的所有完整配对中，至少 {value[0]} 桌必须重赛。")
    if value[1]:
        explanation.append(f"在达到最少重赛桌数的方案中，轮空者最少也曾轮空 {value[1]} 次。")
    if status == "blocked":
        explanation.append("当前仅展示最低代价的例外草案。可结束赛事，或按本俱乐部规则以 --relax 签发。")
    return {"rules": RULE, "round": number, "status": status, "absent": [n for n in state.names if n in absent],
            "cost": dict(zip(FIELDS, value)), "equally_optimal": ways, "explanation": explanation,
            "bye": bye, "bye_history": bye_history, "boards": boards}


def explain(event, player, absent):
    """Partition every pairing by one player's opponent, including a possible bye."""
    state = restore(event)
    active = present(state, absent)
    require(player in active, "explain requires a present player from this roster")
    best, count, pairing = optimum(state, active)
    chosen = next(b if a == player else a for a, b in pairing if player in (a, b))
    partners = [p for p in active if p != player]
    if len(active) % 2:
        partners.append(None)

    order = {p: i for i, p in enumerate(active)}
    options = []
    for partner in partners:
        remaining = [p for p in active if p != player and p != partner]
        suffix, ways, submatch = optimum(state, remaining)
        value = tuple(x + y for x, y in zip(edge(state, player, partner), suffix))
        first_worse = next(({"criterion": key, "global": before, "forced": after}
                            for key, before, after in zip(FIELDS, best, value) if after != before), None)
        full = [(player, partner), *submatch]
        boards = [sorted((a, b), key=order.get) for a, b in full if b is not None]
        boards.sort(key=lambda b: order[b[0]])
        bye = next((a for a, b in full if b is None), None)
        previous = state.byes[player] if partner is None else state.met.get(pair_key(player, partner), [])
        options.append({"partner": partner, "selected": partner == chosen,
                        "previous_rounds": list(previous), "best_cost": dict(zip(FIELDS, value)),
                        "first_worse": first_worse, "optimal_count_with_choice": ways,
                        "witness": {"boards": boards, "bye": bye}})
    return {"rules": RULE, "round": len(event["rounds"]) + 1, "player": player,
            "absent": [p for p in state.names if p in absent],
            "global_status": "strict" if best[:2] == (0, 0) else "requires_exception",
            "optimal_cost": dict(zip(FIELDS, best)), "global_optimal_count": count, "options": options}


def explain_text(report):
    labels = dict(zip(FIELDS, ("重赛桌数", "轮空者既往轮空数", "既往相遇次数总和",
                               "轮空者赛前积分（半分单位）", "桌间积分差之和（半分单位）")))
    player = report["player"]
    state = "有严格解" if report["global_status"] == "strict" else "需要例外"
    lines = [f"第 {report['round']} 轮 · {player} · {state} · 全场有 {report['global_optimal_count']} 种并列最优配对"]
    for opt in report["options"]:
        opponent = "本轮轮空" if opt["partner"] is None else f"对 {opt['partner']}"
        change = opt["first_worse"]
        if change:
            why = f"首个代价差为{labels[change['criterion']]} {change['global']} → {change['forced']}"
        else:
            why = "本轮选定" if opt["selected"] else "同代价备选"
        witness = opt["witness"]
        allocation = "，".join("–".join(pair) for pair in witness["boards"])
        if witness["bye"] is not None:
            allocation += f"，{witness['bye']} 轮空"
        lines.append(f"{player} {opponent}，{why}。固定此选择后的最优方案数 {opt['optimal_count_with_choice']}。")
        lines.append(f"  可以安排 {allocation}")
    return "\n".join(lines)


def card(event, absent, relax):
    state = restore(event)
    return {"event_sha256": digest(event), **plan(state, len(event["rounds"])+1, absent, relax)}


def record(event, filled, relax):
    require(isinstance(filled, dict) and filled.get("event_sha256") == digest(event),
            "card is stale or for a different event")
    expected = card(event, filled.get("absent"), relax)
    require(expected["status"] != "blocked", "strict pairing is impossible; exception requires --relax")
    require(isinstance(filled.get("boards"), list) and len(filled["boards"]) == len(expected["boards"]),
            "incorrect board count")
    games = []
    for row, board in zip(filled["boards"], expected["boards"]):
        require(isinstance(row, dict), "invalid scorecard row")
        result = row.get("result")
        require(isinstance(result, str) and result in POINTS, "every board needs result 1-0, 0-1 or draw")
        board["result"] = result
        games.append(board["players"] + [result])
    require(digest(filled) == digest(expected), "card differs from the issued pairing; edit only result fields")
    round_ = {"absent": expected["absent"], "bye": expected["bye"], "games": games,
              "issued_under": expected["status"]}
    output = {**event, "rounds": event["rounds"] + [round_]}
    restore(output)
    return output


def replay(event):
    state = roster(event)
    timeline = []
    for number, r in enumerate(event["rounds"], 1):
        previous_scores = state.score.copy()
        best, _, _ = apply_at(state, r, number, audit_cost=True)
        used = []
        for a, b, result in r["games"]:
            history = [n for n in state.met[pair_key(a, b)] if n != number]
            used.append({"players": [a, b], "result": result, "met_in_rounds": history,
                         "gap2": abs(previous_scores[a] - previous_scores[b])})
        bye = r["bye"]
        old_byes = [] if bye is None else state.byes[bye][:-1]
        cost = (sum(bool(g["met_in_rounds"]) for g in used), len(old_byes),
                sum(len(g["met_in_rounds"]) for g in used), previous_scores.get(bye, 0),
                sum(g["gap2"] for g in used))
        timeline.append({"round": number, "absent": r["absent"], "bye": bye,
                         "bye_previous_rounds": old_byes, "boards": used,
                         "issued_under": r.get("issued_under", "imported"), "cost": dict(zip(FIELDS, cost)),
                         "optimal_cost": dict(zip(FIELDS, best)), "matches_optimal_cost": cost == best,
                         "standings_after": table(state)})
    return {"rules": RULE, "rounds": timeline, "standings": table(state)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("next", "record", "replay", "explain"):
        sub = commands.add_parser(name)
        sub.add_argument("event", type=Path)
        if name in ("next", "record"):
            sub.add_argument("--relax", action="store_true", help="allow the minimum necessary exceptions")
        if name in ("next", "explain"):
            sub.add_argument("--absent", action="append", default=[], metavar="ID")
        if name == "record":
            sub.add_argument("card", type=Path)
        if name == "explain":
            sub.add_argument("player", help="inspect each possible opponent or bye for this player")
            sub.add_argument("--text", action="store_true", help="print a human-readable comparison")
    args = parser.parse_args()
    try:
        event = read(args.event)
        if args.command == "next":
            output = card(event, args.absent, args.relax)
        elif args.command == "explain":
            output = explain(event, args.player, args.absent)
        elif args.command == "record":
            output = record(event, read(args.card), args.relax)
        else:
            output = replay(event)
        if args.command == "explain" and args.text:
            print(explain_text(output))
        else:
            print(json.dumps(output, indent=2, ensure_ascii=False))
        return 3 if output.get("status") == "blocked" else 0
    except (OSError, ValueError) as exc:
        print(f"swiss: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
