"""Post-registration stress study with heterogeneous record sizes in every flow."""
import csv
import sys
from itertools import product

from byte_turn import Packet, replay, window


def cases():
    families = {
        "same-mean": ((60, 900, 540), (900, 540, 60), (540, 60, 900)),
        "unequal-mean": ((60, 100, 140), (100, 300, 500), (300, 900, 1500)),
    }
    for family, cycles in families.items():
        for shift, horizon in product(range(3), (3000, 12000, 36000)):
            packets = []
            for offset in range(3):
                f = (offset + shift) % 3
                for k in range(420):
                    packets.append(Packet(len(packets) + 1, 0, "ABC"[f], cycles[f][k % 3]))
            for quantum in (None, 150, 450, 900, 1800, 3600):
                run = replay(packets, quantum)
                w = window(run, horizon)
                assert w["continuous_backlog_certified"]
                yield {"family": family, "first": "ABC"[shift], "horizon": horizon,
                       "policy": "rr" if quantum is None else "drr", "quantum": quantum,
                       **w["bytes"], "max_share_error": w["max_share_error"],
                       "peak_lag_bytes": w["peak_lag_bytes"], "all_trace_empty_visits": run.empty_visits}


def main():
    stream = iter(cases())
    first = next(stream)
    writer = csv.DictWriter(sys.stdout, fieldnames=first, lineterminator="\n")
    writer.writeheader()
    writer.writerow(first)
    writer.writerows(stream)


if __name__ == "__main__":
    main()
