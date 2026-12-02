"""Compile annotated standard-chess PGN into independent exercise pages."""
from __future__ import annotations

import argparse
from bisect import bisect_right
from dataclasses import dataclass, field
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor" / "chess-1.11.2.zip"))
import chess
import chess.pgn

RESULTS = {"1-0", "0-1", "1/2-1/2", "*"}
SYMBOLS = {"!": 1, "?": 2, "!!": 3, "??": 4, "!?": 5, "?!": 6}
TOKENS = re.compile(
    r'(?P<space>\s+)|(?P<escape>^%[^\n]*)|'
    r'(?P<tag>\[(?P<key>[A-Za-z][A-Za-z0-9_+#=:-]*)\s+"(?P<value>(?:\\["\\]|[^"\\\r\n])*)"\s*\])|'
    r'(?P<brace>\{[^}]*\})|(?P<semicolon>;[^\n]*)|(?P<open>\()|(?P<close>\))|'
    r'(?P<number>\d+\.+)|(?P<nag>\$\d+|[!?]+)|(?P<word>\*|[^\s(){};\[\]$!?*]+)|(?P<bad>.)',
    re.MULTILINE,
)


class InvalidPGN(ValueError):
    pass


@dataclass(frozen=True)
class Place:
    line: int
    column: int

    def reject(self, message: str):
        raise InvalidPGN(f"line {self.line}, column {self.column}: {message}")


@dataclass
class SourceGame:
    root: chess.pgn.Game
    tags: dict[str, str]
    starts: list = field(default_factory=list)
    positions: dict = field(default_factory=dict)


class Reader:
    def __init__(self, tags, place):
        fen = tags.get("FEN")
        setup = tags.get("SetUp")
        if setup not in (None, "0", "1") or (setup == "1" and not fen) or (setup == "0" and fen):
            place.reject("inconsistent SetUp / FEN tags")
        if "Variant" in tags and tags["Variant"].lower() not in {"standard", "chess", "normal"}:
            place.reject("only standard chess is supported")
        if "Result" in tags and tags["Result"] not in RESULTS:
            place.reject("invalid Result tag")
        try:
            if fen is not None and (len(fen.split()) != 6 or not re.fullmatch(r"[1-9]\d*", fen.split()[-1])):
                raise ValueError("expected six fields and a positive fullmove number")
            self.board = chess.Board(fen if fen is not None else chess.STARTING_FEN)
            if not self.board.is_valid():
                raise ValueError(f"invalid board (status {int(self.board.status())})")
        except ValueError as err:
            place.reject(f"bad FEN: {err}")
        root = chess.pgn.Game()
        root.headers["SetUp"] = "1"
        root.headers["FEN"] = self.board.fen(en_passant="fen")
        self.game = SourceGame(root, tags.copy())
        self.node = root
        self.stack = []
        self.fresh = True
        self.pending = []
        self.numbered = False

    def take(self, kind, value, place):
        if kind in {"brace", "semicolon"}:
            comment = (value[1:-1] if kind == "brace" else value[1:]).strip()
            if self.fresh:
                self.pending.append(comment)
            else:
                self.node.comment = " ".join(filter(None, (self.node.comment, comment)))
        elif kind == "number":
            expected = f"{self.board.fullmove_number}{'.' if self.board.turn else '...'}"
            if self.numbered or value != expected:
                place.reject(f"move number {value!r}, expected {expected}")
            self.numbered = True
        elif kind == "open":
            if self.fresh or self.numbered:
                place.reject("variation must follow a move")
            self.stack.append((self.node, self.board))
            self.board = self.board.copy(stack=1)
            self.board.pop()
            self.node = self.node.parent
            self.fresh = True
        elif kind == "close":
            if not self.stack or self.fresh or self.numbered:
                place.reject("unmatched, empty or incomplete variation")
            self.node, self.board = self.stack.pop()
        elif kind == "nag":
            nag = int(value[1:]) if value.startswith("$") and len(value) <= 4 else SYMBOLS.get(value)
            if self.fresh or self.numbered or nag is None or not 0 <= nag <= 255:
                place.reject(f"invalid annotation {value!r}")
            self.node.nags.add(nag)
        elif kind == "word" and value in RESULTS:
            if self.stack or self.fresh or self.numbered:
                place.reject("result inside unfinished line or game without moves")
            if self.game.tags.get("Result", value) != value:
                place.reject("Result tag disagrees with movetext")
            return True
        elif kind == "word":
            self.move(value, place)
        else:
            place.reject(f"unexpected token {value[:50]!r}")
        return False

    def move(self, value, place):
        normalized = value.replace("0", "O") if value.startswith("0-0") else value
        try:
            move = self.board.parse_san(normalized)
            if not move:
                raise ValueError("null move")
            san = self.board.san(move)
            if normalized not in (san, san.rstrip("+#")):
                raise ValueError(f"expected {san}")
        except ValueError as err:
            place.reject(f"invalid SAN {value[:60]!r}: {err}")
        node = self.node.add_variation(move, starting_comment=" ".join(self.pending))
        if self.fresh:
            self.game.starts.append(node)
        self.game.positions[node] = place
        self.node = node
        self.board.push(move)
        self.fresh = self.numbered = False
        self.pending.clear()


def read_games(text):
    lines = [0, *(m.end() for m in re.finditer("\n", text))]

    def where(offset):
        line = bisect_right(lines, offset)
        return Place(line, 1 + offset - lines[line - 1])

    tags = {}
    reader = None
    for match in TOKENS.finditer(text):
        kind = match.lastgroup
        if kind in {"space", "escape"}:
            continue
        place = where(match.start())
        if kind == "tag":
            if reader is not None:
                place.reject("tag before previous game's result")
            key = match["key"]
            if key in tags:
                place.reject(f"duplicate tag {key}")
            tags[key] = re.sub(r'\\(["\\])', r'\1', match["value"])
            continue
        if reader is None:
            reader = Reader(tags, place)
        if reader.take(kind, match.group(), place):
            yield reader.game
            reader = None
            tags.clear()
    if reader is not None or tags:
        where(len(text)).reject("missing result, closing variation or movetext")


def path_to(node):
    steps = []
    while node.parent is not None:
        steps.append((node.parent.variations.index(node), node.move))
        node = node.parent
    return list(reversed(steps))


def comment_lines(comment):
    if not comment:
        return []
    if "}" in comment:
        return [";" + line for line in comment.splitlines()]
    return ["{" + comment + "}"]


def render(page_id, fen, line):
    lines = [f'[Event "{page_id}"]', '[Site "?"]', '[Date "????.??.??"]', '[Round "?"]',
             '[White "?"]', '[Black "?"]', '[Result "*"]', '[SetUp "1"]', f'[FEN "{fen}"]', ""]
    board = chess.Board(fen)
    for node in line:
        lines.extend(comment_lines(node.starting_comment))
        number = f"{board.fullmove_number}{'.' if board.turn else '...'}"
        move_text = [number, board.san(node.move), *("$" + str(n) for n in sorted(node.nags))]
        lines.append(" ".join(move_text))
        lines.extend(comment_lines(node.comment))
        board.push(node.move)
    lines.append("*")
    return "\n".join(lines) + "\n"


def compile_pages(source):
    data = source.read_bytes()
    text = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    cards = []
    games = []
    pages = {}
    for number, game in enumerate(read_games(text), 1):
        games.append({"game": number, "tags": game.tags})
        for sequence, start in enumerate(game.starts, 1):
            card_id = f"g{number:03d}-v{sequence:03d}"
            steps = path_to(start)
            board = game.root.board()
            prefix = []
            for _, move in steps[:-1]:
                prefix.append(board.san(move))
                board.push(move)
            alternatives = [board.san(child.move) for child in start.parent.variations]
            fen = board.fen(en_passant="fen")
            line = [start, *start.mainline()]
            sans = []
            for node in line:
                sans.append(board.san(node.move))
                board.push(node.move)
            end = board.fen(en_passant="fen")
            question = f"questions/{card_id}.pgn"
            answer = f"answers/{card_id}.pgn"
            pages[question] = render(card_id, fen, [])
            pages[answer] = render(card_id, fen, line)
            # Read the serialized answer with the upstream PGN reader as a second parser.
            reread = chess.pgn.read_game(io.StringIO(pages[answer]))
            if (reread is None or reread.errors or list(reread.mainline_moves()) != [n.move for n in line]
                    or reread.end().board().fen(en_passant="fen") != end):
                raise ValueError(f"could not replay exported {card_id}")
            place = game.positions[start]
            cards.append({"id": card_id, "game": number, "child_path": [i for i, _ in steps],
                          "source_line": place.line, "source_column": place.column,
                          "prefix_san": prefix, "sibling_moves_san": alternatives, "line_san": sans, "start_fen": fen, "end_fen": end,
                          "question": question, "answer": answer})
    if not cards:
        raise InvalidPGN("line 1, column 1: no games")
    index = {"schema": 1, "source_name": source.name, "source_sha256": hashlib.sha256(data).hexdigest(),
             "games": games, "cards": cards}
    pages["index.json"] = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
    return pages, len(games), len(cards)


def show_trace(index, source, card_id):
    card = next((row for row in index["cards"] if row["id"] == card_id), None)
    if card is None:
        raise ValueError(f"unknown exercise ID: {card_id}")
    line, column = card["source_line"], card["source_column"]
    excerpt = source.read_text(encoding="utf-8-sig").split("\n")[line - 1]
    print(f"{card_id}  {source.name}:{line}:{column}  game {card['game']}")
    print("path " + "/".join(map(str, card["child_path"])))
    print(excerpt)
    print(" " * (column - 1) + "^")
    print("Prefix: " + (" ".join(card["prefix_san"]) or "(start)"))
    print("Authored choices: " + " | ".join(card["sibling_moves_san"]))
    print("Selected line: " + " ".join(card["line_san"]))


def run(action, source, output, card_id=None):
    if action == "build" and os.path.lexists(output):
        raise ValueError(f"destination already exists: {output}")
    pages, games, cards = compile_pages(source)
    if action in {"verify", "trace"}:
        found = {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()}
        if set(pages) != found:
            raise ValueError("file list disagrees with the compiled source")
        for name, content in pages.items():
            if (output / name).read_bytes() != content.encode():
                raise ValueError(f"contents differ: {name}")
        if action == "trace":
            show_trace(json.loads(pages["index.json"]), source, card_id)
            return
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output.parent) as stage:
            staged = Path(stage) / "bundle"
            for name, content in pages.items():
                target = staged / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content.encode())
            staged.rename(output)
    print(f"{action}: {games} games, {cards} exercises, {len(pages)} files")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["build", "verify", "trace"])
    parser.add_argument("source", type=Path, help="UTF-8 PGN containing one or more games")
    parser.add_argument("output", type=Path, help="exercise bundle directory")
    parser.add_argument("card_id", nargs="?", help="exercise ID for trace")
    args = parser.parse_args()
    if (args.action == "trace") != bool(args.card_id):
        parser.error("trace requires an exercise ID; build and verify take no ID")
    try:
        run(args.action, args.source, args.output, args.card_id)
    except (OSError, ValueError) as err:
        parser.exit(2, f"variation-press: {err}\n")


if __name__ == "__main__":
    main()
