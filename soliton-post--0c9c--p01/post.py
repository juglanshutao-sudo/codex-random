"""Encode a letter, replay erasures, or decode a received mailbag."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from fountain import MODES, encode, erasures, receive, split_data


def read_bag(path):
    bag = json.loads(path.read_text())
    if not isinstance(bag, dict) or bag.get("format") != "soliton-post/1":
        raise ValueError("unknown mailbag format")
    k, n, w = (bag[key] for key in ("k", "length", "width"))
    if not all(type(i) is int for i in (k, n, w)) or not 1 <= k <= 4096 or n < 0:
        raise ValueError("invalid block dimensions")
    if w != max(1, (n + k - 1) // k) or not re.fullmatch("[0-9a-f]{64}", bag["sha256"]):
        raise ValueError("invalid manifest")
    seen = set()
    rows = []
    if not isinstance(bag["packets"], list):
        raise ValueError("invalid packet list")
    for seq, m, v in bag["packets"]:
        if type(seq) is not int or not 0 <= seq < 2**32 or seq in seen:
            raise ValueError("invalid or duplicated sequence number")
        seen.add(seq)
        if not all(isinstance(s, str) and len(s) == size and re.fullmatch("[0-9a-f]+", s)
                   for s, size in [(m, 2*((k+7)//8)), (v, 2*w)]):
            raise ValueError("invalid packet hex width")
        mask = int(m, 16)
        if not 0 < mask < (1 << k):
            raise ValueError("invalid source indices")
        rows.append((mask, int(v, 16)))
    return bag, rows


def write_bag(path, bag):
    path.write_text(json.dumps(bag, separators=(",", ":")) + "\n")


def run(args):
    if args.input.resolve() == args.output.resolve():
        raise ValueError("input and output must differ")
    if args.action == "send":
        if not 0 <= args.start < 2**32 or not 0 <= args.count <= 2**32 - args.start:
            raise ValueError("sequence out of range")
        data = args.input.read_bytes()
        width, parts = split_data(data, args.k)
        packets = []
        for seq in range(args.start, args.start + args.count):
            mask, value = encode(parts, args.mode, args.seed, seq)
            packets.append([seq, mask.to_bytes((args.k+7)//8, "big").hex(),
                            value.to_bytes(width, "big").hex()])
        bag = dict(format="soliton-post/1", k=args.k, length=len(data), width=width,
                   sha256=hashlib.sha256(data).hexdigest(), packets=packets)
        write_bag(args.output, bag)
        print(f"sent={len(packets)} source_bytes={len(data)} digest={bag['sha256']}")
        return 0
    bag, rows = read_bag(args.input)
    if args.action == "erase":
        drops = erasures(args.seed, args.loss)
        # Validate loss separately even for an empty bag.
        if not 0 <= args.loss <= 1:
            raise ValueError("loss must be between 0 and 1")
        bag["packets"] = [row for row in bag["packets"] if not next(drops)]
        write_bag(args.output, bag)
        print(f"sent={len(rows)} received={len(bag['packets'])}")
        return 0
    report, data = receive(rows, bag["k"], bag["width"], bag["length"], bag["sha256"])
    print(json.dumps(report, sort_keys=True))
    if data is None:
        return 2
    args.output.write_bytes(data)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    send = sub.add_parser("send")
    send.add_argument("--k", type=int, default=24)
    send.add_argument("--seed", type=int, default=0)
    send.add_argument("--start", type=int, default=0)
    send.add_argument("--count", type=int, required=True)
    send.add_argument("--mode", choices=MODES, default="robust")
    erase = sub.add_parser("erase")
    erase.add_argument("--loss", type=float, required=True)
    erase.add_argument("--seed", type=int, default=0)
    get = sub.add_parser("receive")
    for cmd in (send, erase, get):
        cmd.add_argument("input", type=Path)
        cmd.add_argument("output", type=Path)
    try:
        return run(parser.parse_args())
    except (ValueError, OSError, TypeError, KeyError) as exc:
        print(f"mailbag error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
