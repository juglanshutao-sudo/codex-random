"""Capture two aggregate, integer-valued Linux kernel gauges at a target cadence."""
import argparse
import csv
from pathlib import Path
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--count", type=int, default=1025)
    parser.add_argument("--period-ms", type=int, default=100)
    args = parser.parse_args()
    if args.count < 1 or args.period_ms < 1:
        parser.error("count and period must be positive")
    with args.output.open("x", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["elapsed_us", "MemAvailable_kib", "Dirty_kib"])
        origin = time.monotonic_ns()
        for i in range(args.count):
            deadline = origin + i * args.period_ms * 1_000_000
            time.sleep(max(0, deadline - time.monotonic_ns()) / 1e9)
            fields = {}
            for line in Path("/proc/meminfo").read_text().splitlines():
                name, value = line.split(":", 1)
                if name in {"MemAvailable", "Dirty"}:
                    magnitude, unit = value.split()
                    if unit != "kB":
                        raise ValueError(f"unexpected unit {unit}")
                    fields[name] = int(magnitude)
            writer.writerow([(time.monotonic_ns() - origin) // 1000,
                             fields["MemAvailable"], fields["Dirty"]])


if __name__ == "__main__":
    main()
