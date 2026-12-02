"""Escrow Almanac. A simultaneous auction campaign for two archivists."""
import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import random
import re
import secrets
import sys
import tempfile
import uuid

SEATS = ("A", "B")
SUITS = ("Tide", "Star", "Field")
ACTS = ("Accession", "Conservation", "Exhibition")
COINS = 9


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def num(value, low, high):
    return type(value) is int and low <= value <= high


def lots(seed):
    rng = random.Random(seed)
    deck = []
    for act in range(3):
        suits = [0, 1, 2] if act != 1 else [0, 0, 2]
        rng.shuffle(suits)
        values = [1, 2, 3] if act == 0 else [1, 3, 4]
        rng.shuffle(values)
        deck.extend(zip(suits, values))
    return tuple(deck)


@dataclass(frozen=True)
class Position:
    turn: int = 0
    wallets: tuple = (COINS, COINS)
    books: tuple = ((0, 0, 0), (0, 0, 0))
    points: tuple = (0, 0)
    tie: int = 0


def settle(s, lot, a, b):
    require(all(num(x, 0, cap) for x, cap in zip((a, b), s.wallets)), "bid outside wallet")
    winner = s.tie if a == b else int(b > a)
    suit, value = lot
    books = [list(row) for row in s.books]
    before = min(books[winner])
    books[winner][suit] += 1
    pts = list(s.points)
    pts[winner] += value + 4 * (min(books[winner]) - before)
    return Position(s.turn + 1, (s.wallets[0]-a, s.wallets[1]-b),
                    tuple(map(tuple, books)), tuple(pts), 1-s.tie if a == b else s.tie)


@lru_cache(maxsize=20000)
def bounds(s, tail):
    if not tail:
        diff = s.points[0]-s.points[1]
        return diff, diff
    rows = [[bounds(settle(s, tail[0], a, b), tail[1:])
             for b in range(s.wallets[1]+1)] for a in range(s.wallets[0]+1)]
    return max(min(v[0] for v in row) for row in rows), min(max(v[1] for v in col) for col in zip(*rows))


def choices(s, tail, seat):
    require(1 <= len(tail) <= 2, "analysis available in final two lots")
    i = SEATS.index(seat)
    table = []
    for own in range(s.wallets[i]+1):
        payoff = []
        for rival in range(s.wallets[1-i]+1):
            bids = (own, rival) if i == 0 else (rival, own)
            lo, hi = bounds(settle(s, tail[0], *bids), tail[1:])
            payoff.append(lo if i == 0 else -hi)
        table.append({"bid": own, "guarantee": min(payoff), "counterbid": payoff.index(min(payoff))})
    return table


def equilibrium(matrix):
    """Positive shifted payoff LP. Bland pivots; extract both strategies from the tableau."""
    m, n = len(matrix), len(matrix[0])
    shift = 1 - min(min(row) for row in matrix)
    tableau = []
    for i, row in enumerate(matrix):
        tableau.append([Fraction(v + shift) for v in row] +
                       [Fraction(i == k) for k in range(m)] + [Fraction(1)])
    cost = [Fraction(-1)] * n + [Fraction(0)] * (m + 1)
    basic = [n + i for i in range(m)]
    while any(v < 0 for v in cost[:-1]):
        col = next(k for k, v in enumerate(cost[:-1]) if v < 0)
        _, _, pivot = min((row[-1]/row[col], basic[i], i)
                          for i, row in enumerate(tableau) if row[col] > 0)
        direction = [v/tableau[pivot][col] for v in tableau[pivot]]
        for i, row in enumerate(tableau):
            if i != pivot:
                tableau[i] = [a - row[col]*b for a, b in zip(row, direction)]
        cost = [a - cost[col]*b for a, b in zip(cost, direction)]
        tableau[pivot], basic[pivot] = direction, col
    mass = cost[-1]
    a_weights = [v/mass for v in cost[n:n+m]]
    b_weights = [Fraction(0)] * n
    for col, row in zip(basic, tableau):
        if col < n:
            b_weights[col] = row[-1]/mass
    value = 1/mass - shift
    # Verify at the original matrix, independent of the simplex tableau equations.
    lo = min(sum(w*v for w,v in zip(a_weights,col)) for col in zip(*matrix))
    hi = max(sum(w*v for w,v in zip(b_weights,row)) for row in matrix)
    if (lo != value or hi != value or min(a_weights+b_weights) < 0
            or sum(a_weights) != 1 or sum(b_weights) != 1):
        raise ArithmeticError("equilibrium certificate failed")
    return value, a_weights, b_weights


def mixed_analysis(s, tail):
    require(1 <= len(tail) <= 2, "analysis available in final two lots")
    matrix = []
    for a in range(s.wallets[0]+1):
        row = []
        for b in range(s.wallets[1]+1):
            nxt = settle(s,tail[0],a,b)
            if len(tail) == 2:
                # No remaining value of money: spending all is weakly dominant for both.
                nxt = settle(nxt,tail[1],*nxt.wallets)
            row.append(nxt.points[0]-nxt.points[1])
        matrix.append(row)
    value, a_weights, b_weights = equilibrium(matrix)
    return {"expected_margin_A":str(value), "pure_floor_A":max(map(min,matrix)),
            "pure_ceiling_A":min(map(max,zip(*matrix))),
            "strategy":{seat:[{"bid":i,"probability":str(w)} for i,w in enumerate(weights) if w]
                        for seat,weights in zip(SEATS,(a_weights,b_weights))},
            "payoff_matrix_A":matrix}


def opponent(s, deck):
    if len(deck)-s.turn <= 2:
        return max(choices(s, deck[s.turn:], "B"), key=lambda v: v["guarantee"])["bid"]
    suit, value = deck[s.turn]
    budget = s.wallets[1]
    set_chance = s.books[1][suit] == min(s.books[1]) and max(s.books[1]) > 0
    reserves = len(deck) - s.turn - 1
    return min(budget, max(0, (value + 2*set_chance + int(s.tie == 0)) // 2
                           + budget // (reserves+1) - 1))


def digest(order):
    material = [order[k] for k in ("match", "round", "seat", "bid", "salt")]
    return hashlib.sha256(json.dumps(material, separators=(",", ":")).encode()).hexdigest()


def validate_order(order, game, pos, seat):
    require(isinstance(order, dict) and set(order) == {"match","round","seat","bid","salt"}, "bad order format")
    require(order["match"] == game["id"] and order["seat"] == seat and
            num(order["round"], pos.turn+1, pos.turn+1), "order belongs to another match, round or seat")
    require(num(order["bid"], 0, pos.wallets[SEATS.index(seat)]), "bid outside wallet")
    require(isinstance(order["salt"], str) and re.fullmatch("[0-9a-f]{64}", order["salt"]), "bad opening salt")


def replay(game):
    require(isinstance(game, dict) and set(game) == {"version","id","seed","mode","events"}, "bad match fields")
    require(num(game["version"],1,1) and isinstance(game["id"],str) and re.fullmatch("[a-f0-9]{32}", game["id"]), "unknown version or invalid match id")
    require(num(game["seed"],0,2**32-1) and game["mode"] in ("solo","mail") and isinstance(game["events"],list), "invalid setup")
    deck = lots(game["seed"])
    s = Position()
    commits, reveals = {}, {}
    for e in game["events"]:
        require(s.turn < len(deck) and isinstance(e,dict), "invalid event after ending")
        if game["mode"] == "solo":
            require(set(e)=={"bid","rival"} and num(e["rival"],0,s.wallets[1]) and e["rival"] == opponent(s,deck), "invalid solo event")
            s = settle(s, deck[s.turn], e["bid"], e["rival"])
            continue
        seat = e.get("seat")
        require(seat in SEATS, "unknown seat")
        if set(e) == {"seat","commit"}:
            require(seat not in commits and isinstance(e["commit"],str) and re.fullmatch("[a-f0-9]{64}",e["commit"]), "duplicate or invalid commitment")
            commits[seat] = e["commit"]
        else:
            require(set(e)=={"seat","open"} and len(commits)==2 and seat not in reveals, "both commitments must precede each opening")
            order = e["open"]
            validate_order(order, game, s, seat)
            require(digest(order)==commits[seat], "opening differs from commitment")
            reveals[seat] = order["bid"]
            if len(reveals)==2:
                s = settle(s,deck[s.turn],reveals["A"],reveals["B"])
                commits, reveals = {}, {}
    return s, deck, commits, reveals


def read_document(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"duplicate JSON field: {key}")
            result[key] = value
        return result

    return json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique)


def pack(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False)+"\n"


@contextmanager
def lock(path):
    p = Path(str(path)+".lock")
    fd = os.open(p, os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
    try:
        os.close(fd)
        yield
    finally:
        p.unlink()


def create(path, content):
    with open(path, "x", encoding="utf8", opener=lambda f,m: os.open(f,m,0o600)) as out:
        out.write(content)


def update(path, game):
    replay(game)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf8") as f:
        tmp = Path(f.name)
        try:
            f.write(pack(game))
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            tmp.unlink()
            raise
    try:
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)


def report(game):
    s, deck, comm, opened = replay(game)
    result = {"id":game["id"],"mode":game["mode"],"points":s.points,"wallets":s.wallets,
              "books":dict(zip(SEATS,(dict(zip(SUITS,row)) for row in s.books))),
              "tie_priority":SEATS[s.tie], "settled":s.turn}
    actions = game["events"]
    if game["mode"] == "solo":
        pairs = [(e["bid"],e["rival"]) for e in actions]
    else:
        pairs, bids = [], {}
        for event in actions:
            if "open" in event:
                bids[event["seat"]] = event["open"]["bid"]
                if len(bids) == 2:
                    pairs.append((bids["A"],bids["B"]))
                    bids = {}
    prev = Position()
    result["ledger"] = []
    for t,(a,b) in enumerate(pairs):
        award = prev.tie if a == b else int(b > a)
        after = settle(prev,deck[t],a,b)
        result["ledger"].append({"lot":t+1,"suit":SUITS[deck[t][0]],"bids":[a,b],
                                 "winner":SEATS[award],"award":after.points[award]-prev.points[award]})
        prev = after
    if s.turn==len(deck):
        result["winner"] = "draw" if s.points[0]==s.points[1] else SEATS[int(s.points[1]>s.points[0])]
    else:
        result.update(round=s.turn+1,act=ACTS[s.turn//3],remaining_lots=[
            {"suit":SUITS[k],"points":v} for k,v in deck[s.turn:]], committed=sorted(comm), opened=sorted(opened))
    return result


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    cmd = p.add_subparsers(dest="cmd",required=True)
    for name in ("new","show","bid","seal","commit","open","paper","analyze","equilibrium"):
        sub = cmd.add_parser(name)
        sub.add_argument("match", type=Path)
        if name=="new":
            sub.add_argument("--mode", choices=["solo","mail"], default="solo")
            sub.add_argument("--seed", type=int, default=7)
        if name in ("seal","commit","paper","analyze"):
            sub.add_argument("seat",choices=SEATS)
        if name in ("bid","seal"):
            sub.add_argument("amount",type=int)
        if name in ("seal","open"):
            sub.add_argument("order",type=Path)
        if name=="commit":
            sub.add_argument("hash")
    return p


def run(args):
    cmd, path = args.cmd, args.match
    if cmd=="new":
        game={"version":1,"id":uuid.uuid4().hex,"seed":args.seed,"mode":args.mode,"events":[]}
        state=report(game)
        create(path,pack(game))
        return state
    game=read_document(path)
    s, deck, commits, reveals=replay(game)
    if cmd=="show":
        return report(game)
    require(s.turn<len(deck),"campaign finished")
    if cmd in ("analyze", "equilibrium"):
        require(not commits, "decision analysis is available only before the first commitment of a lot")
    if cmd=="equilibrium":
        return mixed_analysis(s,deck[s.turn:])
    if cmd=="analyze":
        return choices(s,deck[s.turn:],args.seat)
    if cmd=="paper":
        return (f"ESCROW ALMANAC  |  SEALED ORDER\nMatch {game['id']}    Seat {args.seat}\n"
                f"Act {ACTS[s.turn//3]}    Lot {s.turn+1}: {SUITS[deck[s.turn][0]]}, {deck[s.turn][1]} points\n"
                f"Wallet {s.wallets[SEATS.index(args.seat)]}    Bid ______    Signature ______________\n"
                "Fold and exchange both signed slips before opening.")
    if cmd=="bid":
        require(game["mode"]=="solo","mail mode requires commitments")
        game["events"].append({"bid":args.amount,"rival":opponent(s,deck)})
    else:
        require(game["mode"]=="mail","sealed orders require mail mode")
        if cmd=="seal":
            require(args.seat not in commits,"seat already committed")
            order={"match":game["id"],"round":s.turn+1,"seat":args.seat,"bid":args.amount,"salt":secrets.token_hex(32)}
            validate_order(order,game,s,args.seat)
            create(args.order,pack(order))
            return digest(order)
        if cmd=="commit":
            game["events"].append({"seat":args.seat,"commit":args.hash})
        else:
            order=read_document(args.order)
            require(isinstance(order,dict),"invalid private order")
            game["events"].append({"seat":order.get("seat"),"open":order})
    update(path,game)
    return report(game)


if __name__=="__main__":
    args=parser().parse_args()
    try:
        if args.cmd in ("commit","bid","open"):
            with lock(args.match):
                result=run(args)
        else:
            result=run(args)
        print(result if isinstance(result,str) else pack(result),end="" if not isinstance(result,str) else "\n")
    except (OSError,ValueError,TypeError,KeyError) as err:
        print(f"auction: {err}",file=sys.stderr)
        sys.exit(2)
