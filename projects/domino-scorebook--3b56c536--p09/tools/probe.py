"""Independent ordered-list oracle; fixed-budget search for teachable solitaire hands."""
from itertools import combinations_with_replacement
from pathlib import Path
import json
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
DECK = list(combinations_with_replacement(range(7), 2))


def histories(seed, rack):
    terminal = []
    def visit(ends, live, route, score):
        moves = []
        for pos, i in enumerate(live):
            tile = rack[i]
            for side, end in enumerate(ends):
                if end not in tile:
                    continue
                far = sum(tile) - end
                changed = (far, ends[1]) if side == 0 else (ends[0], far)
                burn = live[(pos + (1 if side == 0 else -1)) % len(live)] if len(live) > 1 else None
                gain = 1 + far + 3 * (changed[0] == changed[1])
                move = [chr(65 + i), "LR"[side], chr(65 + burn) if burn is not None else None, gain]
                moves.append((move, changed, [j for j in live if j not in (i, burn)]))
        if not moves:
            terminal.append({"score": score, "moves": route})
        for move, changed, rest in moves:
            visit(changed, rest, route + [move], score + move[3])
    visit(tuple(seed), list(range(len(rack))), [], 0)
    return terminal


def analyze(seed, rack):
    leaves = histories(seed, rack)
    optimal = max(leaves, key=lambda h: h["score"])
    worst = min(leaves, key=lambda h: h["score"])
    pool = leaves
    depth = 0
    while len(pool[0]["moves"]) > depth:
        move = min((h["moves"][depth] for h in pool), key=lambda m: (-m[3],m[0],m[1]))
        pool = [h for h in pool if h["moves"][depth] == move]
        depth += 1
    greedy = pool[0]
    return leaves, optimal, worst, greedy


def candidates():
    rng = random.Random(91201)
    chosen = {}
    attempts = []
    for n in (5, 7, 9):
        for trial in range(1, 2001):
            seed, *rack = rng.sample(DECK, n+1)
            leaves, best, worst, greedy = analyze(seed, rack)
            moves = best["moves"]
            starts = {tuple(h["moves"][0]) for h in leaves if h["moves"]}
            sides = {m[1] for m in moves}
            if n == 5:
                ok = 3 <= len(starts) <= 5 and len(moves) == 3 and best["score"] > worst["score"] and len(sides) == 2 and moves[0][0] == "A" and min(rack[0]) > 0 and best["score"] >= 13
            elif n == 7:
                ok = any(a[0] == b[0] and a[2] != b[2] for a in starts for b in starts) and len(moves) == 4 and len(sides) == 2 and greedy["score"] < best["score"]
            else:
                if not moves:
                    continue
                high = max(m[3] for m in starts)
                high_ceiling = max(h["score"] for h in leaves if h["moves"][0][3] == high)
                ends = list(seed)
                for letter, side, _, gain in moves:
                    k = "LR".index(side)
                    ends[k] = sum(rack[ord(letter)-65]) - ends[k]
                late_bonus = ends[0] == ends[1]
                sacrificed = greedy["moves"][0][2] in {m[0] for m in moves}
                ok = len(moves) == 5 and high_ceiling+3 <= best["score"] and sacrificed and late_bonus and len(sides) == 2
            attempts.append([n,trial,len(leaves),best["score"],greedy["score"],bool(ok)])
            if ok:
                chosen[n] = {"seed":seed,"rack":rack,"trial":trial,"best":best,"lower":worst,"greedy":greedy,"terminal_histories":leaves}
                break
        else:
            raise RuntimeError("No deal met the gate in 2000 attempts")
    return {"rng_seed":91201,"columns":["size","trial","leaves","optimal","greedy","selected"],"attempts":attempts,"deals":chosen}


if __name__ == "__main__":
    result = candidates()
    data = json.dumps(result,separators=(",", ":")) + "\n"
    if "--write" in sys.argv:
        (ROOT/"evidence/probe.json").write_text(data)
    elif data != (ROOT/"evidence/probe.json").read_text():
        raise SystemExit("Probe differs from stored raw results")
    for n,d in result["deals"].items():
        print(n, "trial",d["trial"],"seed",d["seed"],"rack",d["rack"],"histories",len(d["terminal_histories"]),"opt",d["best"],"greedy",d["greedy"])
