"""Incremental spreadsheet explorer. Run python3 sheet.py examples/switch.json."""
import argparse
import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from formula import Fault, address, compile_cell, evaluate


@dataclass
class Frame:
    cell: str
    reader: object
    reads: list
    choices: list


def wire(value):
    return value.json() if isinstance(value, Fault) else value


def cycle_fault(path):
    # Rotate to a stable start, preserving the real direction of every read.
    first = path.index(min(path))
    ring = path[first:] + path[:first]
    return Fault("#CYCLE!", cycle=tuple(ring + [ring[0]]))


class Workbook:
    def __init__(self, cells):
        self._sources = {}
        self._expressions = {}
        self._values = {}
        self._reads = {}
        self._users = defaultdict(set)
        self.initial = self.edit(cells)

    def snapshot(self):
        return {"values": {k: wire(v) for k, v in sorted(self._values.items())},
                "reads": {k: sorted(v) for k, v in sorted(self._reads.items())}}

    def _dependents(self, changed):
        dirty = set(changed)
        pending = list(changed)
        while pending:
            for user in self._users.get(pending.pop(), ()):
                if user not in dirty:
                    dirty.add(user)
                    pending.append(user)
        return dirty

    def _replace_reads(self, cell, new, trace):
        old = self._reads.get(cell, set())
        for ref in old - new:
            self._users[ref].remove(cell)
            if not self._users[ref]:
                del self._users[ref]
            trace["removed"].append([cell, ref])
        for ref in new - old:
            self._users[ref].add(cell)
            trace["added"].append([cell, ref])
        if cell in self._sources:
            self._reads[cell] = new
        else:
            self._reads.pop(cell, None)

    def edit(self, changes):
        if not isinstance(changes, dict):
            raise ValueError("cells/set must be an object of address-value pairs")
        normalized, compiled = {}, {}
        for key, raw in changes.items():
            cell = address(key)
            if cell in normalized:
                raise ValueError(f"duplicate normalized address {cell}")
            normalized[cell] = raw
            if raw is not None:
                try:
                    compiled[cell] = compile_cell(raw)
                except ValueError as exc:
                    raise ValueError(f"{cell}: {exc}") from None

        changed = sorted(c for c, raw in normalized.items() if self._sources.get(c) != raw)
        dirty = self._dependents(changed)
        trace = {"edited": changed, "invalidated": sorted(dirty), "evaluated": [],
                 "added": [], "removed": [], "steps": []}
        # Capture the entire old reverse closure before removing any edges.
        for cell in changed:
            if normalized[cell] is None:
                self._sources.pop(cell)
                self._expressions.pop(cell)
                self._replace_reads(cell, set(), trace)
                self._values.pop(cell)
            else:
                self._sources[cell] = normalized[cell]
                self._expressions[cell] = compiled[cell]
        for root in sorted(dirty):
            if root in dirty and root in self._sources:
                self._run(root, dirty, trace)
        trace["added"].sort()
        trace["removed"].sort()
        return trace

    def _run(self, root, dirty, trace):
        frames = []
        active = {}

        def push(cell):
            choices = []
            active[cell] = len(frames)
            frames.append(Frame(cell, evaluate(self._expressions[cell], choices), [], choices))
            trace["evaluated"].append(cell)

        push(root)
        answer = None
        while frames:
            current = frames[-1]
            try:
                ref = current.reader.send(answer)
            except StopIteration as done:
                cell = current.cell
                answer = done.value
                self._replace_reads(cell, set(current.reads), trace)
                self._values[cell] = answer
                dirty.remove(cell)
                trace["steps"].append({"cell": cell, "read_order": current.reads,
                                       "if_choices": current.choices, "value": wire(answer)})
                frames.pop()
                del active[cell]
                continue

            current.reads.append(ref)
            if ref in active:
                answer = cycle_fault([f.cell for f in frames[active[ref]:]])
            elif ref not in self._sources:
                answer = Fault("#REF!", cell=ref)
            elif ref in dirty:
                push(ref)
                answer = None
            else:
                answer = self._values[ref]


def replay(document):
    if not isinstance(document, dict) or "cells" not in document or document.keys() - {"cells","edits"}:
        raise ValueError("document requires 'cells' and optional 'edits'")
    edits = document.get("edits", [])
    if not isinstance(edits, list):
        raise ValueError("edits must be an array")
    book = Workbook(document["cells"])
    yield {"index": 0, "label": "initial", "trace": book.initial, **book.snapshot()}
    for index, edit in enumerate(edits, 1):
        if not isinstance(edit, dict) or "set" not in edit or edit.keys() - {"label","set"}:
            raise ValueError(f"edit {index} requires 'set' and optional 'label'")
        label = edit.get("label", f"edit {index}")
        if not isinstance(label, str):
            raise ValueError(f"edit {index} label must be a string")
        try:
            trace = book.edit(edit["set"])
        except ValueError as exc:
            raise ValueError(f"edit {index}: {exc}") from None
        yield {"index": index, "label": label, "trace": trace, **book.snapshot()}


def unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key}")
        obj[key] = value
    return obj


def format_report(event):
    trace = event["trace"]
    def names(cells):
        return ", ".join(cells) or "—"
    def edges(pairs):
        return ", ".join(f"{src}→{dst}" for src, dst in pairs) or "—"
    print(f'[{event["index"]}] {event["label"]}')
    print("  重算顺序   " + names(trace["evaluated"]))
    print("  新增读取   " + edges(trace["added"]))
    print("  撤销读取   " + edges(trace["removed"]))
    for step in trace["steps"]:
        value = step["value"]
        if isinstance(value, dict):
            value = " ".join(filter(None, [value["error"], value.get("cell"),
                                             "→".join(value.get("cycle", []))]))
        branches = ", ".join("真" if pick else "假" for pick in step["if_choices"])
        print(f'    {step["cell"]} = {value}   读取 {names(step["read_order"])}'
              + (f"   IF {branches}" if branches else ""))


def main():
    parser = argparse.ArgumentParser(description="重放单表编辑，观察实际读取和重算范围")
    parser.add_argument("file", help="JSON 文件；- 表示标准输入")
    parser.add_argument("--json", action="store_true", help="输出各步完整快照和依赖图")
    args = parser.parse_args()
    try:
        source = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        document = json.loads(source, object_pairs_hook=unique_pairs)
        events = list(replay(document))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(events, ensure_ascii=False, indent=2, allow_nan=False))
    else:
        for event in events:
            format_report(event)
    return 0


if __name__ == "__main__":
    sys.exit(main())
