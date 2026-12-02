"""Build or reproduce the on-disk telemetry demonstration in a supplied directory."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from heapq import heapify, heappush, heappop
import json
from pathlib import Path

from codec import pack, unpack


def huffman_reference(counts):
    """Unrestricted two-smallest-weight merge; reference lengths and cost."""
    queue = [(w, (s,)) for s, w in counts.items()]
    heapify(queue)
    lengths = dict.fromkeys(counts, 0)
    while len(queue) > 1:
        a, first = heappop(queue)
        b, second = heappop(queue)
        for s in first + second:
            lengths[s] += 1
        heappush(queue, (a + b, first + second))
    return lengths


def build(directory):
    directory.mkdir(parents=True, exist_ok=True)
    symbols = bytes.fromhex("00 01 02 03 10 11 7f 80 81 a0 fe ff")
    weights = [144, 89, 55, 34, 21, 13, 8, 5, 3, 2, 1, 1]
    pool = b"".join(bytes([s]) * (4*w) for s, w in zip(symbols, weights))
    data = bytes(pool[(i*157+19) % len(pool)] for i in range(len(pool)))
    counts = Counter(data)
    def save_json(name, obj):
        (directory / name).write_text(json.dumps(obj, indent=2) + "\n")
    (directory / "events.bin").write_bytes(data)
    save_json("counts.json", {f"{s:02x}": n for s, n in sorted(counts.items())})
    ordinary = huffman_reference(counts)
    unconstrained = sum(counts[s]*d for s, d in ordinary.items())
    fixed = (len(counts)-1).bit_length() * len(data)
    fields = ["cap", "longest", "payload_bits", "over_unrestricted_bits",
              "fixed_width_bits", "clipped_kraft_used", "kraft_capacity", "frame_bytes"]
    with (directory / "cap-sweep.csv").open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(fields)
        for cap in (4, 5, 6, 8, 11):
            packet, info = pack(data, cap)
            restored, check = unpack(packet)
            if restored != data or check != info:
                raise RuntimeError("round trip failed")
            clipped = sum(1 << (cap - min(d, cap)) for d in ordinary.values())
            writer.writerow([cap, info["used_max_bits"], info["payload_bits"],
                             info["payload_bits"]-unconstrained, fixed, clipped, 1 << cap, len(packet)])
            if cap == 4:
                (directory / "events.ppf").write_bytes(packet)
                save_json("codebook.json", info)
                print(f"cap 4: {info['payload_bits']} payload bits, {info['header_bytes']} header bytes, "
                      f"{info['padding_bits']} pad bits, {len(packet)} frame bytes")
    print(f"{len(data)} decoded bytes, SHA-256 {sha256(data).hexdigest()}")
    print(f"fixed width {fixed} bits; unrestricted {unconstrained} bits (longest {max(ordinary.values())})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    build(parser.parse_args().directory)
