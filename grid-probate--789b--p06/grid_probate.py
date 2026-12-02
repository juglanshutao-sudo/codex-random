#!/usr/bin/env python3
"""Review an Across Lite .puz file and its clue map."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from probate import inspect

MAX_BYTES = 2 * 1024 * 1024


def display(value):
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in str(value))


def render(report):
    header = report["header"]
    title = next((f["text"] for f in report["fields"] if f["role"] == "title"), "")
    lines = [f'{report["status"].upper()}  {display(title)}',
             f'{report["size"]} bytes   SHA-256  {report["sha256"]}']
    if header:
        lines.append(f'{header["width"]} × {header["height"]}    {header["clue_count"]} clues'
                     f'    header @{header["offset"]}    version {header.get("version", "?")}')
    for item in report["checks"]:
        where = ",".join(str(o) for o in item["storage_offsets"])
        lines.append(f'{"PASS" if item["ok"] else "FAIL"}  {display(item["name"]):<18}'
                     f' stored {item["stored"]:04x}   computed {item["computed"]:04x}   @{where}')
    if report["numbers"]:
        lines += ["", "Numbered grid"]
        pad = max(1,len(str(len(report["slots"]))))
        lines += [" ".join((n or "·").rjust(pad) for n in row) for row in report["numbers"]]
        lines += ["", "Clues   (row,column)  length"]
    for slot in report["slots"]:
        clue = slot["clue"]
        lines.append(f'{slot["id"]:<5} ({slot["row"]},{slot["col"]})  {slot["length"]:<3}'
                     f'  {display(clue) if clue is not None else "[unbound]"}')
        crosses = [f'{c["position"]}={c["slot"]}[{c["other_position"]}]' for c in slot["crossings"]]
        if crosses:
            lines.append("      " + "  ".join(crosses))
    for ext in report["extensions"]:
        if ext.get("circled_cells"):
            lines.append(f'Circled cells (row,col)  {ext["circled_cells"]}')
    for cell in report.get("rebus_cells", []):
        lines.append(f'Rebus ({cell["row"]},{cell["col"]})  RTBL {cell["key"]}  {display(cell["text"])}')
    for f in report["findings"]:
        lines.append(f'{f["severity"].upper()}  @{f["offset"]}  {f["code"]}  {display(f["message"])}')
    return "\n".join(lines)+"\n"


def explain_offset(report, position):
    if not 0 <= position < report["size"]:
        raise ValueError(f"offset {position} outside input")
    checks = [item["name"] for item in report["checks"]
              if any(start <= position < end for start, end in item["resolved_ranges"])]
    stored = [item["name"] for item in report["checks"] if position in item["storage_offsets"]]
    fields = [item for item in report["fields"] if item["offset"] <= position <= item["nul"]]
    slots = [slot["id"] for slot in report["slots"]
             if any(slot["clue_offset"] == item["offset"] for item in fields)]
    return dict(offset=position, checksum_inputs=checks, checksum_storage=stored,
                fields=[item["role"] for item in fields], clue_slots=slots)


def write_output(target, content):
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                                         delete=False) as f:
            temp_path = Path(f.name)
            f.write(content)
        os.replace(temp_path, target)
    finally:
        if temp_path:
            temp_path.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("puzzle", type=Path, help="binary .puz input (up to 2 MiB)")
    parser.add_argument("--json", action="store_true", help="machine-readable audit with byte ranges")
    parser.add_argument("-o", "--output", type=Path, help="save report atomically to this path")
    parser.add_argument("--offset", type=int, action="append", default=[],
                        help="trace a zero-based file offset to checksum domains and clue slots; repeatable")
    args = parser.parse_args(argv)
    try:
        if args.output and args.output.exists() and args.output.samefile(args.puzzle):
            raise ValueError("input and output refer to the same file")
        with args.puzzle.open("rb") as f:
            data = f.read(MAX_BYTES+1)
        if len(data) > MAX_BYTES:
            raise ValueError("input exceeds 2 MiB")
        report = inspect(data)
        traces = [explain_offset(report, position) for position in args.offset]
        if traces:
            report["offset_traces"] = traces
        content = json.dumps(report, ensure_ascii=False, indent=2)+"\n" if args.json else render(report)
        if traces and not args.json:
            for trace in traces:
                content += f"@{trace['offset']} " + json.dumps(trace, ensure_ascii=False) + "\n"
        if args.output:
            write_output(args.output, content)
        else:
            sys.stdout.write(content)
    except (OSError, ValueError) as exc:
        print(f"grid-probate: {display(exc)}", file=sys.stderr)
        return 2
    return {"ok":0, "invalid":1, "unsupported":3}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
