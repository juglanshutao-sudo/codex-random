#!/usr/bin/env python3
"""Trace effective kern/ligature rules in classic 8-bit TeX Font Metrics."""
import argparse
import csv
import json
import struct
import sys
from pathlib import Path

UNIT = 1 << 20
BOUNDARY = "boundary"
OPERATIONS = {0: "LIG", 1: "LIG/", 2: "/LIG", 3: "/LIG/",
              5: "LIG/>", 6: "/LIG>", 7: "/LIG/>", 11: "/LIG/>>"}
COLUMNS = ("left", "right", "pc", "offset", "operation", "kern_index", "kern_raw",
           "kern_units", "replacement", "keep_left", "keep_right", "pass_over")


class Font:
    def __init__(self, data):
        if len(data) < 24:
            raise ValueError("byte 0: incomplete TFM size table (need 24 bytes)")
        lf, lh, bc, ec, nw, nh, nd, ni, nl, nk, ne, np = struct.unpack_from(">12h", data)
        counts = (ec - bc + 1, nw, nh, nd, ni, nl, nk, ne, np)
        if min(lf, lh, bc, ec, *counts) < 0 or lh < 2 or ec > 255 or min(nw, nh, nd, ni) < 1:
            raise ValueError("byte 0: invalid subtable sizes or 8-bit character range")
        if lf != 6 + lh + sum(counts) or len(data) != lf * 4:
            raise ValueError(f"byte 0: declared {lf * 4} bytes; file has {len(data)}; check subtable sizes")
        self.design_raw = struct.unpack_from(">i", data, 28)[0]
        if self.design_raw < UNIT:
            raise ValueError("byte 28: design size below 1 pt")
        char_base = (6 + lh) * 4
        width_base = char_base + counts[0] * 4
        self.lig_base = width_base + (nw + nh + nd + ni) * 4
        kern_base = self.lig_base + nl * 4
        self.instructions = list(struct.iter_unpack(">4B", data[self.lig_base:kern_base]))
        self.kerns = struct.unpack_from(f">{nk}i", data, kern_base)
        widths = struct.unpack_from(f">{nw}i", data, width_base)
        for label, values, base in (("width", widths, width_base), ("kern", self.kerns, kern_base)):
            for i, raw in enumerate(values):
                if raw < -(16 * UNIT) or raw >= 16 * UNIT:
                    raise ValueError(f"{label}[{i}] at byte {base + 4*i}: invalid TeX metric sign byte")
        if widths[0] != 0:
            raise ValueError(f"width[0] at byte {width_base}: expected zero sentinel")
        self.widths = {}
        self.starts = {}
        for code in range(bc, ec + 1):
            off = char_base + (code - bc) * 4
            wi, _, tagbyte, entry = struct.unpack_from(">4B", data, off)
            if wi >= nw:
                raise ValueError(f"char_info[{code}] at byte {off}: width index {wi} outside table")
            if wi:
                self.widths[code] = widths[wi]
                if tagbyte & 3 == 1:
                    if entry >= nl:
                        raise ValueError(f"char_info[{code}] at byte {off}: missing lig_kern[{entry}]")
                    self.starts[code] = entry
        self.right_boundary = None
        if nl and self.instructions[0][0] == 255:
            self.right_boundary = self.instructions[0][1]
        if nl and self.instructions[-1][0] == 255:
            _, _, high, low = self.instructions[-1]
            self.starts[BOUNDARY] = 256 * high + low
        self.validate_instructions()

    def validate_instructions(self):
        size = len(self.instructions)
        for pc, (skip, nxt, op, rem) in enumerate(self.instructions):
            prefix = f"lig_kern[{pc}] at byte {self.lig_base + 4 * pc}: "
            if skip > 128:
                if 256 * op + rem >= size:
                    raise ValueError(prefix + f"invalid jump target {256 * op + rem}")
                continue
            if skip < 128 and pc + skip + 1 >= size:
                raise ValueError(prefix + f"mismatch jumps beyond end to {pc + skip + 1}")
            if nxt not in self.widths and nxt != self.right_boundary:
                raise ValueError(prefix + f"unknown right slot {nxt}")
            if op >= 128:
                if (op - 128) * 256 + rem >= len(self.kerns):
                    raise ValueError(prefix + f"invalid kern index {(op - 128) * 256 + rem}")
            elif op not in OPERATIONS or rem not in self.widths:
                raise ValueError(prefix + f"invalid ligature opcode {op} or replacement slot {rem}")

    def walk(self, left):
        """Walk the mismatch path. Redirect at most once, at a real glyph's entry."""
        if left not in self.starts:
            return
        pc = self.starts[left]
        if left != BOUNDARY and self.instructions[pc][0] > 128:
            _, _, hi, lo = self.instructions[pc]
            yield pc, "restart"
            pc = 256 * hi + lo
        while True:
            skip = self.instructions[pc][0]
            if skip > 128:
                yield pc, "halt"
                return
            yield pc, "compare"
            if skip == 128:
                return
            pc += 1 + skip

    def action(self, pc):
        _, _, op, rem = self.instructions[pc]
        result = {"pc": pc, "offset": self.lig_base + 4 * pc}
        if op >= 128:
            idx = (op - 128) * 256 + rem
            raw = self.kerns[idx]
            result.update(operation="KRN", kern_index=idx, kern_raw=raw, kern_units=raw / UNIT)
        else:
            result.update(operation=OPERATIONS[op], replacement=rem, keep_left=bool(op & 2),
                          keep_right=bool(op & 1), pass_over=op >> 2)
        return result

    def trace(self, left, right):
        for slot in (left, right):
            if slot != BOUNDARY and slot not in self.widths:
                raise ValueError(f"slot {slot} is absent in this font")
        if left == right == BOUNDARY:
            raise ValueError("a pair needs at least one real character")
        target = self.right_boundary if right == BOUNDARY else right
        report = {"left": left, "right": right, "design_pt": self.design_raw / UNIT,
                  "left_width_raw": self.widths.get(left), "right_width_raw": self.widths.get(right),
                  "steps": [], "rule": None, "end": "no program for left slot"}
        if target is None:
            report["end"] = "no right boundary character defined"
            return report
        for pc, event in self.walk(left):
            skip, nxt, op, rem = self.instructions[pc]
            if event == "compare":
                if nxt == target:
                    event = "match"
                    report["rule"] = self.action(pc)
                    report["end"] = "first matching rule"
                elif skip == 128:
                    event = "miss-stop"
                    report["end"] = "final comparison missed"
                else:
                    event = f"miss -> {pc + skip + 1}"
            elif event == "halt":
                report["end"] = "unconditional halt"
            else:
                event = f"restart -> {256 * op + rem}"
            report["steps"].append({"pc": pc, "offset": self.lig_base + pc * 4,
                                    "bytes": bytes((skip,nxt,op,rem)).hex(" "), "event": event})
            if report["rule"]:
                break
        return report

    def pairs(self):
        for left in self.starts:
            seen = set()
            for pc, event in self.walk(left):
                right = self.instructions[pc][1]
                if event != "compare" or right in seen:
                    continue
                seen.add(right)
                action = self.action(pc)
                if right in self.widths:
                    yield dict(left=left, right=right, **action)
                if right == self.right_boundary and left != BOUNDARY:
                    yield dict(left=left, right=BOUNDARY, **action)


def slot(text):
    if text == BOUNDARY:
        return text
    try:
        if len(text) == 1 and not text.isdecimal():
            value = ord(text)
        elif text.lower().startswith(("0x", "0o")):
            value = int(text, 0)
        else:
            value = int(text, 10)
        if 0 <= value <= 255:
            return value
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("expected a slot 0..255, 0xNN, 0oNN, one character or 'boundary'")


def render(report):
    print(f"pair {report['left']} / {report['right']}   design {report['design_pt']:g} pt")
    for side in ("left", "right"):
        raw = report[f"{side}_width_raw"]
        if raw is not None:
            print(f"  {side} width {raw:+d}/1048576 design size ({raw / UNIT:+.8f})")
    for step in report["steps"]:
        print(f"  pc {step['pc']:5}   byte {step['offset']:6}   {step['bytes']}   {step['event']}")
    rule = report["rule"]
    print(report["end"])
    if rule and rule["operation"] == "KRN":
        print(f"KRN [{rule['kern_index']}] {rule['kern_raw']:+d}/1048576 design size "
              f"({rule['kern_units']:+.8f})")
    elif rule:
        print(f"{rule['operation']} -> slot {rule['replacement']}   "
              f"keep left={rule['keep_left']}, right={rule['keep_right']}, pass over={rule['pass_over']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    trace = commands.add_parser("trace", help="explain one ordered pair")
    trace.add_argument("file", type=Path)
    trace.add_argument("left", type=slot)
    trace.add_argument("right", type=slot)
    trace.add_argument("--json", action="store_true")
    pairs = commands.add_parser("pairs", help="write effective rules to CSV")
    pairs.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        with args.file.open("rb") as stream:
            font = Font(stream.read(32767 * 4 + 1))
        if args.command == "trace":
            report = font.trace(args.left, args.right)
            if args.json:
                print(json.dumps(report, indent=2))
            else:
                render(report)
        else:
            writer = csv.DictWriter(sys.stdout, fieldnames=COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(font.pairs())
    except (ValueError, OSError) as err:
        parser.exit(2, f"{args.file}: {err}\n")


if __name__ == "__main__":
    main()
