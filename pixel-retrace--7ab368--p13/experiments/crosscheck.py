"""Seeded oracle: pull each output cell through draw transforms, then brute edit all sites."""
from pathlib import Path
import itertools
import json
import random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from retrace import parse, run, solve, trace, Problem


def reference(p):
    result = []
    for y in range(p.height):
        row = ""
        for x in range(p.width):
            pigment = p.background
            for name,(base,ox,oy,n,dx,dy,flip) in p.draws.items():
                for i in range(n):
                    tile = p.tiles[p.swaps.get((name,i),(base,0))[0]]
                    a,b = x-ox-dx*i,y-oy-dy*i
                    h,w = len(tile.rows),len(tile.rows[0])
                    if not (0 <= a < w and 0 <= b < h):
                        continue
                    char = tile.rows[~b if "y" in flip else b][~a if "x" in flip else a]
                    if char != ".":
                        pigment = p.shades.get((name,i,char),(char,0))[0]
            row += pigment
        result.append(row)
    return result


def brute(p, xy, dest, pins):
    before = reference(p)
    result = set()
    def check(kind,color,cost,source):
        after = reference(parse("\n".join(source)))
        if after[xy[1]][xy[0]] != dest or any(after[y][x]!=before[y][x] for x,y in pins):
            return
        result.add((f"{kind}/{color}",cost,tuple(after)))
    for name,t in p.tiles.items():
        for y,row in enumerate(t.rows):
            for x,c in enumerate(row):
                if c == ".":
                    continue
                for ink in p.inks:
                    if c == ink:
                        continue
                    newrow = row[:x]+ink+row[x+1:]
                    lines = p.lines.copy()
                    lines[t.lines[y]] = newrow
                    check("literal",ink,1,lines)
                    for draw,d in p.draws.items():
                        for inst in range(d[3]):
                            swap = p.swaps.get((draw,inst))
                            if (swap[0] if swap else d[0]) != name:
                                continue
                            rows = t.rows.copy()
                            rows[y] = newrow
                            lines = [*p.lines,"tile oracle",*rows,"end"]
                            clause = f"swap {draw} {inst} oracle"
                            if swap:
                                lines[swap[1]] = clause
                            else:
                                lines.append(clause)
                            check("fork",ink,len(rows)+3,lines)
    for draw,d in p.draws.items():
        for inst,old,new in itertools.product(range(d[3]),p.inks,p.inks):
            existing = p.shades.get((draw,inst,old))
            if new == (existing[0] if existing else old):
                continue
            lines = p.lines.copy()
            clause = f"shade {draw} {inst} {old} {new}"
            if existing:
                lines[existing[1]] = clause
            else:
                lines.append(clause)
            check("shade",new,1,lines)
    return result


def main():
    rng = random.Random(713)
    frames = solves = answers = empty = coincident = 0
    for i in range(64):
        body = ["canvas 5 3 a","ink a #111111","ink b #222222","ink c #333333"]
        for stamp in ("t","mask"):
            body += [f"tile {stamp}",*["".join(rng.choices(".abc",k=2)) for _ in range(2)],"end"]
        body += [f"draw row t {rng.randint(-1,1)} 0 2 {rng.randint(0,2)} 0 {rng.choice(('-','x','y','xy'))}",
                 f"draw cap mask {rng.randrange(4)} 1 1 0 0 -"]
        if i%2:
            body.append("shade row 1 b c")
        if i%3 == 1:
            body.append("swap row 1 mask")
        p = parse("\n".join(body))
        before,stack = run(p)
        assert before == reference(p)
        frames += 1
        xy = (rng.randrange(5),rng.randrange(3)) if i%4 == 0 or not stack else rng.choice(list(stack))
        dest = rng.choice([ink for ink in p.inks if ink != before[xy[1]][xy[0]]])
        pins = [(rng.randrange(5),rng.randrange(3))] if i%2 else []
        result = solve(p,[(xy,dest)],pins)
        actual = set()
        for a in result["candidates"]:
            after = reference(parse(a["source"]))
            assert after == a["after"]
            delta = [[x,y,before[y][x],c] for y,row in enumerate(after) for x,c in enumerate(row) if before[y][x]!=c]
            assert delta == a["delta"] and a["collateral"] == len(delta)-1
            actual.add((a["id"],a["source_lines"],tuple(after)))
            answers += 1
        oracle = brute(p,xy,dest,pins)
        assert actual == oracle,(i,actual,oracle)
        solves += 1
        empty += not bool(actual)
        coincident += len({item[2] for item in actual}) < len(actual)
    invalid = ["canvas 0 1 a", "ink a #GG0011", "tile t\na\naa\nend", "tile t\na",
               "canvas 1 1 a\nink a #000000\ndraw c missing 0 0 1 0 0 -",
               "ink a #000000\ncanvas 1 1 a\nshade missing 0 a a"]
    for src in invalid:
        try:
            parse(src)
        except Problem:
            continue
        raise AssertionError(src)
    tide = parse(Path(__file__).resolve().parents[1].joinpath("examples/tide.loom").read_text())
    hit = trace(tide,(3,2))
    assert len(hit["layers_back_to_front"]) == 3 and hit["layers_back_to_front"][-1]["tile"] == "foam"
    print(json.dumps(dict(seed=713,frames=frames,oracle_comparisons=solves,valid_sources_replayed=answers,
                          no_solution_cases=empty,cases_with_same_image_different_edits=coincident,
                          invalid_sources_rejected=len(invalid)),indent=2))


if __name__ == "__main__":
    main()
