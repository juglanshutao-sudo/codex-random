#!/usr/bin/env python3
"""Inspect Go variations from an FF[4] collection."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from review import choose, history, replay
from rules import LETTERS
from sgftree import parse


def clean(text):
    """Make controls visible in printed SGF-supplied labels."""
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in text)


def summary(r):
    loc = f"#{r.node.id} (line {r.node.line}, byte {r.node.start})"
    if r.error:
        return f"{loc}  {r.error}: {clean(r.detail)}"
    label = clean(" ".join(r.props.get("N", [])))
    captures = ("  takes " + ",".join(r.captured)) if r.captured else ""
    return f"{loc}  m{r.pos.moves} {r.action}{captures}  {label}".rstrip()


def as_record(r, include_board=True):
    n = r.node
    data = dict(id=n.id, parent=n.parent, children=n.children, line=n.line,
                byte=n.start, action=r.action, properties=r.props, warnings=r.warnings,
                status=r.error or "ok")
    if r.error:
        data.update(detail=r.detail, cause=r.cause)
    else:
        data.update(moves=r.pos.moves, capture=r.captured, by_black=r.pos.taken_black,
                    by_white=r.pos.taken_white, next=r.pos.next_player)
        if include_board:
            data["board"] = r.pos.rows()
    return data


def show(path, game):
    target = path[-1]
    for r in path:
        print(summary(r))
        for warning in r.warnings:
            print("  !", warning)
    if not target.pos:
        return
    pos = target.pos
    print(f"\n    {LETTERS[:pos.width]}    X Black · O White · . empty")
    for row, stones in zip(LETTERS, pos.rows()):
        print(f"  {row} {stones}")
    print(f"\nPrisoners by Black {pos.taken_black} · by White {pos.taken_white} · next {pos.next_player}")
    for key in ("GN", "PB", "PW", "KM", "RU", "RE"):
        if key in game[0].props:
            print(f"{key}  {clean(' '.join(game[0].props[key]))}")
    for value in target.props.get("C", []):
        print("Comment  " + clean(value))
    for child in target.node.children:
        print("  →", summary(game[child - 1]))


def compare(left, right):
    for path in (left, right):
        if path[-1].error:
            raise ValueError("selected line is invalid: " + summary(path[-1]))
    shared = 0
    for a, b in zip(left, right):
        if a.node.id != b.node.id:
            break
        shared += 1
    a, b = left[-1].pos, right[-1].pos
    def endpoint(path):
        pos = path[-1].pos
        return dict(node=path[-1].node.id, line=[r.node.id for r in path[shared:]],
                    next=pos.next_player, moves=pos.moves,
                    prisoners_by_black=pos.taken_black, prisoners_by_white=pos.taken_white,
                    simple_ko_forbidden=pos.simple_ko_forbidden())
    symbols = ".XO"
    changes = [dict(point=a.label(i), left=symbols[x], right=symbols[y])
               for i, (x, y) in enumerate(zip(a.board, b.board)) if x != y]
    return dict(shared_node=left[shared-1].node.id,
                left=endpoint(left), right=endpoint(right), changed_points=changes)


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, meaning in (("tree", "list all nodes, forks, and diagnostics"),
                          ("audit", "emit JSON with every board and diagnosis"),
                          ("show", "select an exact node or a variation"),
                          ("compare", "compare positions reached by two variations"),
                          ("extract", "export the path up to the selected node to a new SGF")):
        command = sub.add_parser(name, help=meaning)
        command.add_argument("source", type=Path)
        if name in {"show", "extract", "compare"}:
            command.add_argument("--game", type=int, default=1, help="one-based game number")
            command.add_argument("--at", default="main", help="quoted '#ID', main, or choices e.g. 1.2")
        if name == "compare":
            command.add_argument("--with", dest="other", required=True, help="second variation or node")
        if name == "extract":
            command.add_argument("destination", type=Path, help="new file, must not exist")
    args = parser.parse_args()
    raw = args.source.read_bytes()
    games = parse(raw)
    if args.command in {"tree", "audit"}:
        results = [replay(nodes) for nodes in games]
        if args.command == "audit":
            report = dict(schema="branch-goban/1", policy="simple-ko/no-suicide",
                          source_sha256=hashlib.sha256(raw).hexdigest(),
                          games=[[as_record(r) for r in rows] for rows in results])
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            for index, game in enumerate(results, 1):
                name = clean(" ".join(game[0].props.get("GN", [])))
                print(f"Game {index} · {name}")
                for r in game:
                    children = ", ".join(f"#{n}" for n in r.node.children)
                    parent = f"#{r.node.parent}" if r.node.parent else "root"
                    print(f"  {summary(r)}  ← {parent}" + (f"  → [{children}]" if children else ""))
        return int(any(r.error for rows in results for r in rows))
    if not 1 <= args.game <= len(games):
        raise ValueError(f"expected --game 1..{len(games)}")
    game = replay(games[args.game - 1])
    path = history(game, choose(game, args.at))
    if args.command == "compare":
        print(json.dumps(compare(path, history(game, choose(game, args.other))), indent=2))
        return 0
    if args.command == "show":
        show(path, game)
        return int(bool(path[-1].error))
    if path[-1].error:
        raise ValueError("selected line is invalid: " + summary(path[-1]))
    content = b"(\n" + b"\n".join(raw[r.node.start:r.node.end].rstrip() for r in path) + b"\n)\n"
    with args.destination.open("xb") as output:
        output.write(content)
    print(f"Saved {len(path)} nodes to {args.destination}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(run())
    except (ValueError, OSError) as exc:
        print(f"goban: {clean(str(exc))}", file=sys.stderr)
        sys.exit(2)
