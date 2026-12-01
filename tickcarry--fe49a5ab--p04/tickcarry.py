"""Allocate integer audio sample positions to rational video frame boundaries."""
import argparse
import csv
from dataclasses import dataclass
from fractions import Fraction as F
from math import gcd, lcm
from pathlib import Path
import sys


POLICIES = ("frame_round", "packet_reset", "carry", "clip_reset")
CLOCKS = ("continuous", "independent")


@dataclass(frozen=True)
class Packet:
    clip: str
    frames: int
    fps: F
    source_in: F | None = None


def read_plan(path):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, None)
        base = ["clip", "frames", "fps"]
        if header not in (base, base + ["source_in"]):
            raise ValueError("expected clip,frames,fps with optional source_in column")
        packets = []
        for row in reader:
            try:
                if len(row) != len(header):
                    raise ValueError("wrong number of fields")
                clip, length, rate = row[:3]
                source_in = F(row[3]) if len(row) == 4 and row[3] else None
                if source_in is not None and source_in < 0:
                    raise ValueError("source_in must be nonnegative")
                p = Packet(clip, int(length), F(rate), source_in)
                if not clip.strip() or p.frames < 1 or p.fps <= 0:
                    raise ValueError()
            except (ValueError, ZeroDivisionError) as exc:
                raise ValueError(f"invalid packet at line {reader.line_num}") from exc
            packets.append(p)
    if not packets:
        raise ValueError("empty packet plan")
    return packets


class Phase:
    """Fractional credit before the next emission; 1/2 chooses nearest, ties up."""
    def __init__(self, source_samples=F(0)):
        credit = (source_samples + F(1, 2)) % 1
        self.numerator, self.denominator = credit.as_integer_ratio()

    def set_rate(self, duration):
        common = gcd(self.numerator, self.denominator)
        self.numerator //= common
        self.denominator //= common
        units = lcm(self.denominator, duration.denominator)
        self.numerator *= units // self.denominator
        self.denominator = units
        self.step = duration.numerator * (units // duration.denominator)

    def advance(self):
        samples, self.numerator = divmod(self.numerator + self.step, self.denominator)
        return samples


def nearest(value):
    """Absolute-boundary oracle for nonnegative exact rational times."""
    return (2 * value.numerator + value.denominator) // (2 * value.denominator)


def trace(packets, sample_rate, policy, clock):
    if sample_rate <= 0 or policy not in POLICIES or clock not in CLOCKS:
        raise ValueError("invalid rate, policy or clock")
    total = anchor = frame = 0
    elapsed = F(0)
    phase = Phase()
    previous = None
    for packet_id, packet in enumerate(packets, 1):
        new_clip = packet.clip != previous or packet.source_in is not None
        source = (packet.source_in or F(0)) * sample_rate
        if clock == "independent" and new_clip:
            # Map the new rounded source in-point onto the previous output endpoint.
            anchor += nearest(elapsed) - nearest(source)
            elapsed = source
        if policy == "packet_reset":
            phase = Phase()
        elif policy == "clip_reset" and new_clip:
            phase = Phase(source)
        step = F(sample_rate) / packet.fps
        phase.set_rate(step)
        for within in range(1, packet.frames + 1):
            width = nearest(step) if policy == "frame_round" else phase.advance()
            frame += 1
            total += width
            elapsed += step
            ideal = anchor + elapsed
            oracle = anchor + nearest(elapsed)
            yield dict(frame=frame, packet=packet_id, clip=packet.clip, samples=width,
                       end=total, oracle=oracle, grid_error=total-oracle,
                       phase_error=total-ideal, width_error=width-step,
                       packet_end=int(within == packet.frames))
        previous = packet.clip


def summary(rows):
    peak_grid = peak_phase = peak_width = peak_cut = 0
    bad_cuts = 0
    for row in rows:
        peak_grid = max(peak_grid, abs(row["grid_error"]))
        peak_phase = max(peak_phase, abs(row["phase_error"]))
        peak_width = max(peak_width, abs(row["width_error"]))
        if row["packet_end"]:
            bad_cuts += int(row["grid_error"] != 0)
            peak_cut = max(peak_cut, abs(row["phase_error"]))
    return dict(frames=row["frame"], end=row["end"], oracle_end=row["oracle"],
                end_error=row["grid_error"], peak_grid=peak_grid,
                peak_phase=peak_phase, peak_width=peak_width, peak_cut=peak_cut,
                offgrid_cuts=bad_cuts)


def cases():
    for name, fps in (("24", "24"), ("25", "25"), ("ntsc30", "30000/1001"),
                      ("ntsc60", "60000/1001"), ("film", "24000/1001")):
        for pattern, lengths in (("whole", [300]), ("ones", [1]*300),
                                 ("aligned", [5]*60), ("edits", [1, 2, 7]*30)):
            packets = [Packet(str(i//3) if pattern == "edits" else "A", n, F(fps))
                       for i, n in enumerate(lengths)]
            yield f"{name}-{pattern}", packets
    yield "mixed", [Packet("A", 7, F(24)), Packet("A", 11, F(30000, 1001)),
                    Packet("B", 1, F(60000, 1001)), Packet("C", 23, F(24000, 1001))]


def study():
    for name, packets in cases():
        for rate in (44100, 48000):
            for clock in CLOCKS:
                for policy in POLICIES:
                    yield dict(case=name, rate=rate, clock=clock, policy=policy,
                               **summary(trace(packets, rate, policy, clock)))


def write_rows(rows):
    first = next(rows)
    out = csv.DictWriter(sys.stdout, fieldnames=list(first), lineterminator="\n")
    out.writeheader()
    out.writerow(first)
    out.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    show = sub.add_parser("trace", help="emit one CSV row per video frame")
    show.add_argument("plan")
    show.add_argument("--rate", type=int, default=48000)
    show.add_argument("--policy", choices=POLICIES, default="carry")
    show.add_argument("--clock", choices=CLOCKS, default="continuous")
    sub.add_parser("study", help="run all prespecified comparisons")
    args = parser.parse_args()
    try:
        if args.command == "trace":
            write_rows(trace(read_plan(args.plan), args.rate, args.policy, args.clock))
        else:
            write_rows(study())
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"tickcarry: {exc}\n")


if __name__ == "__main__":
    main()
