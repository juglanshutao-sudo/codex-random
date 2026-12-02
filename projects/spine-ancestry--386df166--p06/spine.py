#!/usr/bin/env python3
"""Trace tab-separated Humdrum spines across simultaneous path records."""
import argparse
import json
import io
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

PATH = {"*^", "*v", "*x", "*+", "*-"}


class ScoreError(ValueError):
    def __init__(self, line, column, message):
        where = f"line {line}" + (f", column {column}" if column else "")
        super().__init__(f"{where}: {message}")


@dataclass(frozen=True)
class Node:
    number: int
    roots: tuple
    parents: tuple
    birth: tuple
    event: str


class Trace:
    def __init__(self):
        self.nodes = {}
        self.rows = []
        self.root_count = 0
        self.current = []
        self.types = {}

    def node(self, parents, line, column, event, kind=None):
        number = len(self.nodes) + 1
        if parents:
            roots = tuple(sorted({r for p in parents for r in self.nodes[p].roots}))
        else:
            self.root_count += 1
            roots = (self.root_count,)
        self.nodes[number] = Node(number, roots, tuple(parents), (line, column), event)
        self.types[number] = kind
        return number

    def path(self, tokens, line):
        old = self.current
        exchanges = [i for i, tok in enumerate(tokens) if tok == "*x"]
        if len(exchanges) not in (0, 2):
            raise ScoreError(line, exchanges[0] + 1, "exchange requires exactly two *x fields")
        new = []
        i = 0
        while i < len(old):
            n, op = old[i], tokens[i]
            kind = self.types[n]
            if op == "*v":
                end = i + 1
                while end < len(old) and tokens[end] == "*v":
                    end += 1
                if end - i < 2:
                    raise ScoreError(line, i + 1, "join requires adjacent *v fields")
                if any(self.types[p] != kind for p in old[i:end]):
                    raise ScoreError(line, i + 1, "joining spines have different exclusive interpretations")
                new.append(self.node(old[i:end], line, i + 1, "join", kind))
                i = end
                continue
            if op == "*^":
                for side in ("split-left", "split-right"):
                    new.append(self.node([n], line, i + 1, side, kind))
            elif op == "*+":
                new.extend((n, self.node([], line, i + 1, "add")))
            elif op == "*x":
                partner = exchanges[1] if i == exchanges[0] else exchanges[0]
                new.append(old[partner])
            elif op == "*":
                new.append(n)
            elif op != "*-":
                raise ScoreError(line, i + 1, "path indicators can share a row only with paths or *")
            i += 1
        return new

    def read(self, records):
        number = 0
        for number, record in enumerate(records, 1):
            raw = record.rstrip("\r\n")
            if raw.startswith("!!"):
                self.rows.append(dict(line=number, kind="global", text=raw))
                continue
            tokens = raw.split("\t")
            if "" in tokens:
                raise ScoreError(number, tokens.index("") + 1, "empty field or record")
            if "**" in tokens and raw.startswith("*"):
                raise ScoreError(number, tokens.index("**") + 1, "exclusive interpretation needs a name")
            if not self.current:
                for c, tok in enumerate(tokens, 1):
                    if not tok.startswith("**"):
                        raise ScoreError(number, c, "a segment must open with exclusive interpretations")
                self.current = [self.node([], number, c, "start", t) for c, t in enumerate(tokens, 1)]
            before = self.current
            if len(tokens) != len(before):
                raise ScoreError(number, None, f"expected {len(before)} fields, found {len(tokens)}")
            for c, (n, tok) in enumerate(zip(before, tokens), 1):
                if self.types[n] is None and not tok.startswith("**"):
                    raise ScoreError(number, c, "added spine needs an exclusive interpretation")
            if raw.startswith("*"):
                for c, tok in enumerate(tokens, 1):
                    if not tok.startswith("*"):
                        raise ScoreError(number, c, "missing * in interpretation record")
                if PATH.intersection(tokens):
                    kind = "path"
                    self.current = self.path(tokens, number)
                else:
                    kind = "interpretation"
                    for n, tok in zip(before, tokens):
                        if tok.startswith("**"):
                            self.types[n] = tok
            elif raw.startswith("!"):
                kind = "local"
                for c, tok in enumerate(tokens, 1):
                    if not tok.startswith("!"):
                        raise ScoreError(number, c, "missing ! in local comment")
            else:
                kind = "data"
                for c, tok in enumerate(tokens, 1):
                    if tok.startswith(("*", "!")):
                        raise ScoreError(number, c, "interpretation or comment field in data record")
            self.rows.append(dict(line=number, kind=kind, tokens=tokens, nodes=before, after=self.current))
        if self.current:
            raise ScoreError(number + 1, None, "end of input with unterminated spines")
        return self

    def extract(self, root):
        if not 1 <= root <= self.root_count:
            raise ValueError(f"root {root} does not exist (score has {self.root_count} roots)")
        yield "line\tcolumn\tnode\troots\ttoken"
        for row in self.rows:
            if row["kind"] == "data":
                for c, (n, tok) in enumerate(zip(row["nodes"], row["tokens"]), 1):
                    roots = self.nodes[n].roots
                    if root in roots:
                        yield f"{row['line']}\t{c}\t{n}\t{','.join(map(str, roots))}\t{tok}"

    def why(self, line, column):
        """Return only the ancestor subgraph for one physical input field."""
        if not 1 <= line <= len(self.rows):
            raise ValueError(f"line {line} is outside the score")
        row = self.rows[line - 1]
        if row["kind"] == "global":
            raise ScoreError(line, None, "global record has no spine fields")
        if not 1 <= column <= len(row["nodes"]):
            raise ScoreError(line, column, "column is outside this record")
        target = row["nodes"][column - 1]
        family = set()
        pending = [target]
        while pending:
            n = pending.pop()
            if n not in family:
                family.add(n)
                pending.extend(self.nodes[n].parents)
        events = []
        for n in sorted(family):
            node = self.nodes[n]
            event_line, first = node.birth
            record = self.rows[event_line - 1]
            inputs = []
            for offset in range(max(1, len(node.parents))):
                index = first - 1 + offset
                inputs.append({"column": index + 1, "token": record["tokens"][index]})
            events.append({**asdict(node), "input_fields": inputs})
        moves = []
        for prior in self.rows[:line - 1]:
            if prior["kind"] != "path":
                continue
            after = {n: i for i, n in enumerate(prior["after"], 1) if n in family}
            for i, n in enumerate(prior["nodes"], 1):
                if n in after and after[n] != i:
                    moves.append({"line": prior["line"], "node": n, "from": i,
                                  "to": after[n], "operator": prior["tokens"][i - 1]})
        return {"field": {"line": line, "column": column, "token": row["tokens"][column-1],
                          "node": target, "roots": self.nodes[target].roots},
                "events": events, "moves": moves}

    def json(self):
        return {"nodes": [asdict(n) for n in self.nodes.values()], "rows": self.rows}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    trace = commands.add_parser("trace", help="write the lineage graph and record coordinates as JSON")
    trace.add_argument("score", help="UTF-8 Humdrum file or - for stdin")
    extract = commands.add_parser("extract", help="write matching physical data fields as TSV")
    extract.add_argument("score", help="UTF-8 Humdrum file or - for stdin")
    extract.add_argument("--root", type=int, required=True, help="1-based root number")
    why = commands.add_parser("why", help="trace one physical field back through all ancestor branches")
    why.add_argument("score", help="UTF-8 Humdrum file or - for stdin")
    why.add_argument("line", type=int, help="1-based physical line")
    why.add_argument("column", type=int, help="1-based tab-delimited field")
    args = cli.parse_args()
    try:
        if args.score == "-":
            score = Trace().read(io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8-sig"))
        else:
            with Path(args.score).open(encoding="utf-8-sig") as records:
                score = Trace().read(records)
        if args.command == "trace":
            print(json.dumps(score.json(), ensure_ascii=False))
        elif args.command == "why":
            print(json.dumps(score.why(args.line, args.column), ensure_ascii=False, indent=2))
        else:
            for line in score.extract(args.root):
                print(line)
    except (ValueError, OSError) as error:
        print(f"spine: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
