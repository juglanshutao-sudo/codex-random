#!/usr/bin/env python3
"""Pixel Retrace. A finite, nonrecursive stamp language and its inverse editor."""
import argparse
from collections import Counter
from dataclasses import dataclass
from difflib import unified_diff
import json
from pathlib import Path
import re
import sys


class Problem(ValueError):
    pass


@dataclass
class Tile:
    rows: list
    lines: list


@dataclass
class Program:
    lines: list
    width: int
    height: int
    background: str
    inks: dict
    tiles: dict
    draws: dict
    swaps: dict
    shades: dict


def require(ok, message):
    if not ok:
        raise Problem(message)


def bounded(value, low, high):
    require(re.fullmatch(r"-?[0-9]{1,5}", value), f"expected integer, got {value!r}")
    n = int(value)
    require(low <= n <= high, f"integer must be in {low}..{high}")
    return n


def parse(source):
    require(len(source) <= 65536, "source exceeds 65536 characters")
    lines = source.splitlines()
    inks, tiles, draws, swaps, shades = {}, {}, {}, {}, {}
    canvas = None
    tile = None
    name = r"[A-Za-z][A-Za-z0-9_]{0,31}"
    for i, raw in enumerate(lines):
        line = raw.strip()
        if not line or line.startswith("//"):
            continue
        words = line.split()
        op, *a = words
        try:
            if tile is not None:
                t = tiles[tile]
                if line == "end":
                    require(t.rows, "empty tile")
                    tile = None
                else:
                    require(re.fullmatch("[a-z.]{1,32}", line) and len(t.rows) < 32, "invalid raster row or height")
                    require(not t.rows or len(line) == len(t.rows[0]), "ragged tile")
                    t.rows.append(line)
                    t.lines.append(i)
            elif op == "ink" and len(a) == 2:
                key, color = a
                require(re.fullmatch("[a-z]", key) and key not in inks, "invalid or duplicate ink")
                require(re.fullmatch("#[0-9a-fA-F]{6}", color), "expected #RRGGBB")
                require(color.lower() not in inks.values(), "RGB must uniquely identify an ink")
                inks[key] = color.lower()
            elif op == "canvas" and len(a) == 3:
                require(canvas is None, "duplicate canvas")
                canvas = bounded(a[0], 1, 64), bounded(a[1], 1, 64), a[2]
            elif op == "tile" and len(a) == 1:
                tile = a[0]
                require(re.fullmatch(name, tile) and tile not in tiles, "invalid or duplicate tile")
                tiles[tile] = Tile([], [])
            elif op == "draw" and len(a) == 8:
                label, stamp, x, y, count, dx, dy, flip = a
                require(re.fullmatch(name, label) and label not in draws, "invalid or duplicate draw")
                require(flip in ("-", "x", "y", "xy"), "flip must be -, x, y or xy")
                draws[label] = (stamp, bounded(x,-4096,4096), bounded(y,-4096,4096),
                                bounded(count,1,64), bounded(dx,-4096,4096), bounded(dy,-4096,4096), flip)
            elif op in ("swap", "shade") and len(a) == (3 if op == "swap" else 4):
                label, idx, *args = a
                key = (label, bounded(idx,0,63))
                table = swaps if op == "swap" else shades
                if op == "shade":
                    key += (args[0],)
                require(key not in table, f"duplicate {op}")
                table[key] = args[-1], i
            else:
                raise Problem("unknown instruction or wrong number of arguments")
        except Problem as error:
            raise Problem(f"line {i+1}: {error}") from None
    require(tile is None, "missing end")
    require(canvas and canvas[2] in inks, "missing canvas or unknown background")
    for label, t in tiles.items():
        require(all(c == "." or c in inks for row in t.rows for c in row), f"{label}: unknown ink in tile")
    for label, d in draws.items():
        require(d[0] in tiles, f"{label}: unknown tile {d[0]}")
    for label, idx, *extra in [*swaps, *shades]:
        require(label in draws and idx < draws[label][3], f"unknown draw instance {label}[{idx}]")
    for key,(stamp,_) in swaps.items():
        require(stamp in tiles, f"{key}: unknown swap tile")
    for key,(ink,_) in shades.items():
        require(key[2] in inks and ink in inks, f"{key}: unknown shade ink")
    work = 0
    for label, d in draws.items():
        for idx in range(d[3]):
            t = tiles[swaps.get((label,idx),(d[0],None))[0]]
            work += len(t.rows) * len(t.rows[0])
    require(work <= 32768, "drawing budget exceeds 32768 tile cells")
    return Program(lines, *canvas, inks, tiles, draws, swaps, shades)


@dataclass(frozen=True)
class Hit:
    draw: str
    instance: int
    tile: str
    u: int
    v: int
    raw: str
    ink: str
    flip: str
    origin: tuple
    source_line: int


def run(p):
    frame = [[p.background]*p.width for _ in range(p.height)]
    stacks = {}
    for label,(base,x,y,n,dx,dy,flip) in p.draws.items():
        for idx in range(n):
            tile = p.swaps.get((label,idx),(base,None))[0]
            t = p.tiles[tile]
            ox, oy = x+idx*dx, y+idx*dy
            for v,row in enumerate(t.rows):
                for u,raw in enumerate(row):
                    px = ox + (len(row)-1-u if "x" in flip else u)
                    py = oy + (len(t.rows)-1-v if "y" in flip else v)
                    if raw == "." or not (0 <= px < p.width and 0 <= py < p.height):
                        continue
                    ink = p.shades.get((label,idx,raw),(raw,None))[0]
                    stack = stacks.setdefault((px,py),[])
                    stack.append(Hit(label,idx,tile,u,v,raw,ink,flip,(ox,oy),t.lines[v]+1))
                    frame[py][px] = ink
    return ["".join(row) for row in frame], stacks


def trace(p, xy):
    frame, stacks = run(p)
    hits = stacks.get(xy,[])
    sharing = []
    if hits:
        node = hits[-1]
        sharing = [list(pos) for pos, pile in sorted(stacks.items(), key=lambda kv: kv[0][::-1])
                   if (pile[-1].tile,pile[-1].u,pile[-1].v) == (node.tile,node.u,node.v)]
    x,y = xy
    return {"xy":xy, "ink":frame[y][x], "background":p.background,
            "layers_back_to_front":[vars(h) for h in hits], "same_visible_literal":sharing}


def proposals(p, hit):
    t = p.tiles[hit.tile]
    key = hit.draw,hit.instance
    shade_key = (*key,hit.raw)

    def set_clause(lines, table, k, clause):
        if k in table:
            lines[table[k][1]] = clause
        else:
            lines.append(clause)

    clone = "fork"
    number = 0
    while clone in p.tiles:
        number += 1
        clone = f"fork{number}"
    for ink in p.inks:
        if ink != hit.raw:
            row = t.rows[hit.v]
            changed = row[:hit.u]+ink+row[hit.u+1:]
            lines = p.lines.copy()
            ln = t.lines[hit.v]
            lines[ln] = lines[ln].replace(row,changed,1)
            yield f"literal/{ink}", 1, lines
            lines = p.lines.copy()
            rows = t.rows.copy()
            rows[hit.v] = changed
            lines.extend([f"tile {clone}", *rows, "end"])
            set_clause(lines,p.swaps,key,f"swap {hit.draw} {hit.instance} {clone}")
            yield f"fork/{ink}", len(rows)+3, lines
        if ink != hit.ink:
            lines = p.lines.copy()
            set_clause(lines,p.shades,shade_key,f"shade {hit.draw} {hit.instance} {hit.raw} {ink}")
            yield f"shade/{ink}", 1, lines


def solve(p, wants, pins):
    before, stacks = run(p)
    rejected = Counter()
    answers = []
    report = {"before":before, "enumerated":0, "rejected":rejected, "candidates":answers}
    demand = {}
    for xy,ink in [*wants, *((xy,before[xy[1]][xy[0]]) for xy in pins)]:
        x,y = xy
        if xy in demand and demand[xy] != ink:
            report["reason"] = f"conflicting constraints at {x},{y}"
            return report
        demand[xy] = ink
    anchor = next((xy for xy,color in wants if before[xy[1]][xy[0]] != color), None)
    if anchor is None:
        report["reason"] = "already satisfied"
        return report
    if anchor not in stacks:
        report["reason"] = "background has no editable stamp"
        return report
    goal_coords = {xy for xy,_ in wants}
    report["anchor"] = anchor
    for label,cost,lines in proposals(p,stacks[anchor][-1]):
        report["enumerated"] += 1
        src = "\n".join(lines)+"\n"
        try:
            updated = parse(src)
        except Problem:
            rejected["language limits"] += 1
            continue
        after,_ = run(updated)
        if any(after[y][x] != color for (x,y),color in wants):
            rejected["goal"] += 1
            continue
        if any(after[y][x] != before[y][x] for x,y in pins):
            rejected["pin"] += 1
            continue
        delta = [[x,y,before[y][x],b] for y,row in enumerate(after)
                 for x,b in enumerate(row) if before[y][x] != b]
        collateral = sum((x,y) not in goal_coords for x,y,_,_ in delta)
        patch = list(unified_diff(p.lines,lines,fromfile="before.loom",tofile="after.loom",lineterm=""))
        answers.append(dict(id=label, source_lines=cost, collateral=collateral, delta=delta, diff=patch,
                            after=after, source=src))
    answers.sort(key=lambda a:(a["source_lines"],a["collateral"],a["id"]))
    if not answers:
        report["reason"] = "no single edit in the selected domain satisfies the constraints"
    return report


def coord(p, value):
    fields = value.split(",")
    require(len(fields)==2, "coordinate must be x,y")
    return bounded(fields[0],0,p.width-1), bounded(fields[1],0,p.height-1)


def svg(p, frame):
    step = 20
    rows = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {p.width} {p.height}" width="{step*p.width}" height="{step*p.height}" shape-rendering="crispEdges">']
    for y,row in enumerate(frame):
        for x,c in enumerate(row):
            rows.append(f'<rect x="{x}" y="{y}" width="1" height="1" fill="{p.inks[c]}"/>')
    return "\n".join([*rows,"</svg>",""])


def main():
    parser = argparse.ArgumentParser(description="Trace a pixel or repair its generating program.")
    commands = parser.add_subparsers(dest="command", required=True)
    for verb in ("render","trace","solve"):
        sub = commands.add_parser(verb)
        sub.add_argument("file",type=Path)
        if verb == "render":
            sub.add_argument("--svg",type=Path, help="write a new SVG file")
        if verb == "trace":
            sub.add_argument("cell",help="x,y; origin is top left")
        if verb == "solve":
            sub.add_argument("--want",required=True,action="append",metavar="X,Y=INK")
            sub.add_argument("--pin",action="append",default=[],metavar="X,Y")
            sub.add_argument("--json",action="store_true")
            sub.add_argument("--pick",metavar="ID")
            sub.add_argument("--write",type=Path,metavar="NEW_SOURCE")
    args = parser.parse_args()
    try:
        require(args.file.stat().st_size <= 262144, "input file exceeds byte budget")
        p = parse(args.file.read_text(encoding="utf8"))
        if args.command == "render":
            frame,_ = run(p)
            if args.svg:
                with args.svg.open("x",encoding="utf8") as f:
                    f.write(svg(p,frame))
            print("\n".join(frame))
        elif args.command == "trace":
            print(json.dumps(trace(p,coord(p,args.cell)),indent=2))
        else:
            require(bool(args.pick)==bool(args.write), "--pick and --write must be supplied together")
            wants = []
            for w in args.want:
                xy,sep,ink = w.partition("=")
                require(sep and ink in p.inks, f"unknown goal ink in {w!r}")
                wants.append((coord(p,xy),ink))
            report = solve(p,wants,[coord(p,x) for x in args.pin])
            if args.pick:
                chosen = next((a for a in report["candidates"] if a["id"] == args.pick),None)
                require(chosen, "candidate unavailable for these constraints")
                with args.write.open("x",encoding="utf8") as f:
                    f.write(chosen["source"])
            if args.json:
                print(json.dumps(report,indent=2))
            else:
                print(f'{report["enumerated"]} proposals; {len(report["candidates"])} valid.')
                if report.get("reason"):
                    print(report["reason"])
                for a in report["candidates"]:
                    print(f'\n{a["id"]}   source lines {a["source_lines"]}   collateral pixels {a["collateral"]}')
                    print("\n".join(a["diff"]))
                    print("changed (x,y,from,to)", a["delta"])
                    print("\n".join(a["after"]))
        return 0
    except (Problem,OSError,UnicodeError) as error:
        print(f"retrace: {error}",file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
