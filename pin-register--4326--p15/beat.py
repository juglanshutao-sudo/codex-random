#!/usr/bin/env python3
"""Simulate a one-bit synchronous netlist and write a two-phase CSV trace."""
import argparse
import csv
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from checks import load_checks, mismatch
from circuit import CircuitError, compile_net, validate_frames


def unique_keys(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise CircuitError(f"duplicate JSON key {name!r}")
        result[name] = value
    return result


def save_vcd(path, names, regs, phases):
    identifiers = {name: f"v{i}" for i, name in enumerate(["clk", *names])}
    tmp = None
    try:
        with NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="ascii") as out:
            tmp = Path(out.name)
            print("$timescale 1 ns $end\n$scope module bench $end", file=out)
            for name, code in identifiers.items():
                kind = "reg" if name in regs else "wire"
                print(f"$var {kind} 1 {code} {name} $end", file=out)
            print("$upscope $end\n$enddefinitions $end", file=out)
            previous = {}
            for _, phase, time, frame in phases:
                print(f"#{time}", file=out)
                if not previous:
                    print("$dumpvars", file=out)
                values = {"clk": int(phase == "after"), **frame}
                for name, code in identifiers.items():
                    if previous.get(name) != values[name]:
                        print(f"{values[name]}{code}", file=out)
                if not previous:
                    print("$end", file=out)
                previous = values
            print(f"#{time + 5}\n0{identifiers['clk']}", file=out)
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("netlist", type=Path)
    parser.add_argument("stimulus", type=Path)
    parser.add_argument("--vcd", type=Path, help="write a scalar VCD waveform")
    parser.add_argument("--expect", type=Path, help="check sparse CSV observations")
    args = parser.parse_args()
    try:
        sources = [args.netlist, args.stimulus] + ([args.expect] if args.expect else [])
        if args.vcd and any(args.vcd.resolve() == path.resolve() or
                            (args.vcd.exists() and args.vcd.samefile(path))
                            for path in sources):
            raise CircuitError("VCD output must differ from input paths")
        net = compile_net(args.netlist.read_text(encoding="utf-8"))
        data = json.loads(args.stimulus.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
        frames = validate_frames(data, net.inputs)
        names = net.names
        checks = load_checks(args.expect, set(names), len(frames))
        if args.vcd:
            save_vcd(args.vcd, names, net.regs, net.phases(frames))
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(["tick", "phase", "time_ns", *names])
        failure = None
        before = {}
        for tick, phase, time, frame in net.phases(frames):
            if phase == "before":
                before = frame
            if checks and failure is None:
                failure = mismatch(net, checks, tick, phase, time, frame, before)
            writer.writerow([tick, phase, time, *(frame[n] for n in names)])
        if failure:
            print(f"beat: {failure}", file=sys.stderr)
            return 1
    except (ValueError, OSError, csv.Error) as exc:
        print(f"beat: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
