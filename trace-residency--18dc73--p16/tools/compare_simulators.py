"""Compare the physical occupancy of two real simulations against their HDL schedule."""
import argparse
import csv
import io
from contextlib import redirect_stdout
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import residency


def summary(path, signal, start, end):
    csv_text = io.StringIO()
    with redirect_stdout(csv_text):
        residency.main([str(path), "--signal", signal, "--start", f"{start}ns",
                        "--end", f"{end}ns", "--unit", "ns"])
    return list(csv.DictReader(io.StringIO(csv_text.getvalue())))


def compare(icarus, ghdl):
    # Both testbenches drive the same pair of words through the end of the
    # contention sequence. Icarus turns off dumping at t=10ns.
    schedule = ["ZZZZ"] * 2 + ["0011"] * 3 + ["0XXX"] * 3 + ["0100"] * 2
    windows = 0
    for start in range(10):
        for end in range(start + 1, 11):
            lhs = summary(icarus, "top.link", start, end)
            rhs = summary(ghdl, "turnaround.link", start, end)
            assert len(lhs) == len(rhs) == 4
            for offset, (a, b) in enumerate(zip(lhs, rhs)):
                assert a["signal"] == f"top.link[{3 - offset}]" and b["signal"] == f"turnaround.link[{3 - offset}]"
                assert a["tick_size"] == "1ns" and b["tick_size"] == "1fs"
                assert int(a["start_tick"]) == start and int(b["start_tick"]) == start * 10**6
                assert int(a["end_tick"]) == end and int(b["end_tick"]) == end * 10**6
                for state in "01XZU":
                    expected = sum(word[offset] == state for word in schedule[start:end])
                    assert int(a[f"{state}_ns"]) == int(b[f"{state}_ns"]) == expected
                    assert int(a[f"{state}_ticks"]) == expected
                    assert int(b[f"{state}_ticks"]) == expected * 10**6
            windows += 1
    return windows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--icarus", type=Path, default=ROOT / "samples/turnaround.vcd")
    parser.add_argument("--ghdl", type=Path, default=ROOT / "samples/turnaround-ghdl.vcd")
    args = parser.parse_args()
    tested = compare(args.icarus, args.ghdl)
    print(f"Icarus 1ns/tick and GHDL 1fs/tick: {tested} physical windows; "
          f"{tested * 4} bit windows; {tested * 4 * 5} state durations agree with both HDL schedules.")
