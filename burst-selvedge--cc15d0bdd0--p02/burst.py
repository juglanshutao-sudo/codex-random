"""Exhaustive solid-burst experiments on byte-sized extended Hamming words."""
import argparse
import csv
import json
from dataclasses import asdict, dataclass
from pathlib import Path

DATA = (3, 5, 6, 7)   # one-based Hamming positions, least significant data first
WORD = ("clean", "corrected", "rejected", "miscorrected", "silent")
FRAME = ("recovered", "rejected", "miscorrected_only", "silent_only", "mixed")
SYMBOLS = "GRMSX"
DEFAULT_PAYLOAD = "0123456789abcdef" * 2
DEFAULT_DEPTHS = (1, 2, 4, 8, 16)


def encode(nibble):
    word = sum(((nibble >> i) & 1) << (p - 1) for i, p in enumerate(DATA))
    for p in (1, 2, 4):
        check = sum((word >> (i - 1)) & 1 for i in range(1, 8) if i & p) % 2
        word |= check << (p - 1)
    return word | ((word.bit_count() % 2) << 7)


def unpack(word):
    return sum(((word >> (p - 1)) & 1) << i for i, p in enumerate(DATA))


@dataclass(frozen=True)
class Decision:
    syndrome: int
    odd: int
    flipped_position: int | None
    reported: str
    data: int | None


def decode(received):
    syndrome = 0
    for position in range(1, 8):
        if received & (1 << (position - 1)):
            syndrome ^= position
    odd = received.bit_count() % 2
    if odd:
        position = syndrome or 8
        return Decision(syndrome, odd, position, "corrected",
                        unpack(received ^ (1 << (position - 1))))
    if syndrome:
        return Decision(syndrome, odd, None, "rejected", None)
    return Decision(syndrome, odd, None, "clean", unpack(received))


def word_result(decision, original):
    if decision.reported == "rejected":
        return 2
    if decision.data != original:
        return 3 if decision.reported == "corrected" else 4
    return 1 if decision.reported == "corrected" else 0


def frame_result(counts):
    if counts[2]:
        return 1
    if counts[3] and counts[4]:
        return 4
    if counts[3]:
        return 2
    return 3 if counts[4] else 0


def wiring(words, depth):
    """A wire index selects an original word index and its zero-based bit."""
    if depth < 1 or words % depth:
        raise ValueError("depth must be positive and divide the payload length")
    return [(base + row, column)
            for base in range(0, words, depth)
            for column in range(8) for row in range(depth)]


def trace(payload, depth, start, width):
    route = wiring(len(payload), depth)
    if start < 0 or width < 1 or start + width > len(route):
        raise ValueError("the positive-width burst must fit in the frame")
    sent = [encode(nibble) for nibble in payload]
    received = sent.copy()
    hits = {}
    for wire in range(start, start + width):
        word, bit = route[wire]
        received[word] ^= 1 << bit
        hits.setdefault(word, []).append((wire, bit + 1))
    counts = [0] * len(WORD)
    rows, output = [], []
    for i, value in enumerate(received):
        decision = decode(value)
        state = word_result(decision, payload[i])
        counts[state] += 1
        output.append(decision.data)
        if i in hits:
            rows.append(dict(word=i, original=payload[i], sent_hex=f"{sent[i]:02x}",
                             received_hex=f"{value:02x}", hits=hits[i],
                             **asdict(decision), truth=WORD[state]))
    accepted = counts[2] == 0
    return dict(depth=depth, start=start, width=width,
                outcome=FRAME[frame_result(counts)], words=dict(zip(WORD, counts)),
                delivered_hex="".join(format(v, "x") for v in output) if accepted else None,
                affected=rows)


def sweep(payload, depth):
    route = wiring(len(payload), depth)
    bits = len(route)
    # Each row grows in start-index order. Applying one additional wire flip
    # extends a burst from width w to w+1 while changing just one word.
    maps = [bytearray() for _ in range(bits)]
    frames = [[0] * len(FRAME) for _ in range(bits)]
    totals = [[0] * len(WORD) for _ in range(bits)]
    decisions = [decode(v) for v in range(256)]
    states = {n: [word_result(d, n) for d in decisions] for n in set(payload)}
    clean = [encode(n) for n in payload]
    for start in range(bits):
        received = clean.copy()
        counts = [len(payload), 0, 0, 0, 0]
        for offset, (i, bit) in enumerate(route[start:]):
            table = states[payload[i]]
            counts[table[received[i]]] -= 1
            received[i] ^= 1 << bit
            counts[table[received[i]]] += 1
            state = frame_result(counts)
            maps[offset].append(ord(SYMBOLS[state]))
            frames[offset][state] += 1
            for k, count in enumerate(counts):
                totals[offset][k] += count
    for j, (outcomes, fc, wc) in enumerate(zip(maps, frames, totals)):
        row = dict(depth=depth, width=j + 1, starts=len(outcomes),
                   **dict(zip(FRAME, fc)), accepted_bad=sum(fc[2:]),
                   **{f"word_{name}": n for name, n in zip(WORD, wc)})
        yield row, outcomes.decode("ascii")


def write_scan(payload, depths, output):
    output.mkdir(parents=True, exist_ok=True)
    with (output / "counts.csv").open("w", newline="") as stats, (
            output / "starts.csv").open("w", newline="") as raw:
        writer = None
        raw_writer = csv.writer(raw)
        raw_writer.writerow(["depth", "width", "outcomes_in_start_order"])
        trials = 0
        for depth in depths:
            for row, outcomes in sweep(payload, depth):
                if writer is None:
                    writer = csv.DictWriter(stats, fieldnames=row)
                    writer.writeheader()
                writer.writerow(row)
                raw_writer.writerow((depth, row["width"], outcomes))
                trials += row["starts"]
    manifest = dict(model="one contiguous run of flipped bits, within frame",
                    payload="".join(format(n, "x") for n in payload), depths=depths,
                    outcomes=dict(zip(SYMBOLS, FRAME)), trials=trials)
    (output / "run.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return trials


def main():
    parser = argparse.ArgumentParser(
        description="Trace or exhaustively enumerate SECDED(8,4) burst flips.")
    subs = parser.add_subparsers(dest="command", required=True)
    one = subs.add_parser("trace", help="follow one burst through the decoder")
    one.add_argument("--depth", type=int, required=True)
    one.add_argument("--start", type=int, required=True, help="zero-based wire index")
    one.add_argument("--width", type=int, required=True)
    scan = subs.add_parser("scan", help="write per-width counts and per-start outcomes")
    scan.add_argument("--depths", type=int, nargs="+", help="default: supported depths among 1,2,4,8,16")
    scan.add_argument("--out", type=Path, required=True)
    for cmd in (one, scan):
        cmd.add_argument("--payload", default=DEFAULT_PAYLOAD,
                         help="one hexadecimal digit per codeword")
    args = parser.parse_args()
    if not args.payload or any(c not in "0123456789abcdefABCDEF" for c in args.payload):
        parser.error("payload must contain one or more hexadecimal digits")
    payload = tuple(int(c, 16) for c in args.payload)
    try:
        if args.command == "trace":
            print(json.dumps(trace(payload, args.depth, args.start, args.width), indent=2))
        else:
            depths = args.depths or [d for d in DEFAULT_DEPTHS if not len(payload) % d]
            if len(set(depths)) != len(depths) or any(d < 1 or len(payload) % d for d in depths):
                parser.error("depths must be distinct positive divisors of the payload length")
            trials = write_scan(payload, depths, args.out)
            print(f"{trials} bursts over {len(depths)} depths. Results in {args.out}")
    except (ValueError, OSError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
