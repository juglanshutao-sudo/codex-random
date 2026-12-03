"""Line-oriented PGSolver game and complete single-strategy solution files."""
from dataclasses import dataclass
import json
import re

MAX_VERTICES = 400
GAME = re.compile(r'(\d+)\s+(\d+)\s+([01])\s+(\d+(?:\s*,\s*\d+)*)'
                  r'(?:\s+("(?:[^"\\]|\\.)*"))?\s*;')
SOLUTION = re.compile(r'(\d+)\s+([01])(?:\s+(\d+))?\s*;')


@dataclass(frozen=True)
class Vertex:
    priority: int
    owner: int
    edges: tuple
    label: str | None = None


def records(source, header, pattern):
    rows = {}
    size = None
    for line_number, raw in enumerate(source.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        match = re.fullmatch(header + r'\s+(\d+)\s*;', line)
        if match and not rows and size is None:
            size = int(match[1])
            continue
        match = pattern.fullmatch(line)
        if not match:
            raise ValueError(f"line {line_number}: invalid {header} record")
        vertex = int(match[1])
        if vertex in rows:
            raise ValueError(f"line {line_number}: duplicate vertex {vertex}")
        if len(rows) >= MAX_VERTICES:
            raise ValueError(f"limit {MAX_VERTICES} vertices")
        rows[vertex] = match.groups()[1:]
    if not rows:
        raise ValueError("file contains no vertex records")
    if sorted(rows) != list(range(len(rows))):
        raise ValueError("vertex IDs must fill 0 through n-1")
    if size is not None and size not in (len(rows), len(rows)-1):
        raise ValueError(f"{header} header disagrees with number of vertices")
    return rows


def read_game(source):
    rows = records(source, "parity", GAME)
    game = {}
    for v, (p, owner, successors, label) in sorted(rows.items()):
        edges = tuple(map(int, successors.split(',')))
        if len(edges) != len(set(edges)):
            raise ValueError(f"vertex {v}: repeated successor")
        if any(w not in rows for w in edges):
            raise ValueError(f"vertex {v}: unknown successor")
        game[v] = Vertex(int(p), int(owner), edges, json.loads(label) if label else None)
    return game


def read_solution(source):
    rows = records(source, "paritysol", SOLUTION)
    return {v: (int(win), int(move) if move is not None else None)
            for v, (win, move) in rows.items()}


def game_text(game):
    lines = [f"parity {len(game)-1};"]
    for v, node in sorted(game.items()):
        successors = ','.join(map(str, node.edges))
        label = ' ' + json.dumps(node.label, ensure_ascii=False) if node.label is not None else ''
        lines.append(f"{v} {node.priority} {node.owner} {successors}{label};")
    return '\n'.join(lines) + '\n'


def solution_text(solution):
    lines = [f"paritysol {len(solution)};"]
    for v, (winner, move) in sorted(solution.items()):
        choice = '' if move is None else f' {move}'
        lines.append(f"{v} {winner}{choice};")
    return '\n'.join(lines) + '\n'
