"""Replay a FIFO event list in Icarus and compare every observed register and read."""
import argparse
import json
import os
import shlex
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from ferry import parse, run
from verify import schedules

HERE = Path(__file__).resolve().parent
FIELDS = ["index","wrote","read","data_out","wb","rb","wg","rg","r_to_w1","r_to_w2",
          "w_to_r1","w_to_r2","full","empty","reset_n"]


def tool(variable, default):
    return [os.environ.get(variable, default), *shlex.split(os.environ.get(variable+"_FLAGS",""))]


def replay(cases):
    compiler, runner = tool("IVERILOG","iverilog"), tool("VVP","vvp")
    results = {}
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        binaries = {}
        for name, depth, events in cases:
            if depth not in binaries:
                executable = folder/f"depth{depth}.vvp"
                subprocess.run([*compiler, "-g2012", "-s", "replay_tb",
                                f"-Preplay_tb.AW={depth.bit_length()-1}", "-o", str(executable),
                                str(HERE/"rtl/async_fifo.sv"), str(HERE/"rtl/replay_tb.sv")], check=True)
                binaries[depth] = executable
            stimulus = folder/"vectors.txt"
            with stimulus.open("w") as output:
                for event in events:
                    fields = ("W" in event.edges, "R" in event.edges, event.put is not None,
                              event.take, event.put or 0)
                    print(*(int(v) for v in fields),file=output)
            result = subprocess.run([*runner, str(binaries[depth]), f"+events={stimulus}"],
                                    capture_output=True, text=True, check=True)
            rtl = [line.split()[1:] for line in result.stdout.splitlines() if line.startswith("ROW ")]
            report = run(depth, events)
            if len(rtl) != len(events):
                raise ValueError(f"{name}: expected {len(events)} rows, got {len(rtl)}")
            last_data = 0
            for i, (values, expected) in enumerate(zip(rtl,report["trace"],strict=True)):
                if expected["read"]:
                    last_data = expected["out"]
                want = dict(expected,index=i,data_out=last_data,reset_n=1)
                for key,sample in zip(FIELDS,values,strict=True):
                    if sample != str(int(want[key])):
                        raise ValueError(f"{name}: t={expected['t']} {key}: RTL={sample}, model={want[key]}")
            results[name] = dict(depth=depth, events=len(events), reads=report["summary"]["reads"],
                                 writes=report["summary"]["writes"])
    return dict(simulator="Icarus Verilog", compared_columns=FIELDS, cases=results,
                total_events=sum(v["events"] for v in results.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", nargs="?", type=Path, help="custom event JSON (default: seven presets)")
    args = parser.parse_args()
    try:
        cases = schedules() if args.trace is None else [
            (args.trace.stem,*parse(json.loads(args.trace.read_text(encoding="utf8"))))]
        print(json.dumps(replay(cases), indent=2))
    except (OSError, ValueError, subprocess.CalledProcessError) as err:
        parser.exit(2,f"rtl_check: {err}\n")


if __name__ == "__main__":
    main()
