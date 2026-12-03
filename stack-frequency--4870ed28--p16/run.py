"""File CLI for the RNS1 laboratory."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from rans import LOW, MAX_FRAME, MAX_RAW, decode, pack, parse, unpack

EXAMPLE = Path(__file__).resolve().parent / "examples" / "shift.txt"


def read_limited(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("file exceeds single-frame limit")
    return data


def write_atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            os.replace(temp, path)
        finally:
            if temp.exists():
                temp.unlink()


def report(data, start, steps):
    frame = parse(data)
    rows = []
    raw = decode(frame, rows.append, start, steps)
    return dict(format="RNS1", frame_bytes=len(data), decoded_bytes=len(raw),
                bits=frame.bits, initial_state=frame.state, terminal_state=LOW,
                side_bytes=len(frame.side), raw_crc32=f"{frame.raw_crc:08x}",
                model=[dict(symbol=s, base=b, freq=f) for s, (b, f) in frame.model.items()],
                transitions=rows)


def nonnegative(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("must be nonnegative")
    return number


def main():
    parser = argparse.ArgumentParser(description="逆栈频码 · byte rANS lab")
    subs = parser.add_subparsers(dest="command", required=True)
    for name in ("pack", "unpack"):
        sub = subs.add_parser(name)
        sub.add_argument("source", type=Path)
        sub.add_argument("target", type=Path)
        if name == "pack":
            sub.add_argument("--bits", type=int, default=12)
    trace = subs.add_parser("trace", help="validate and replay one frame as JSON")
    trace.add_argument("source", type=Path)
    trace.add_argument("--start", type=nonnegative, default=0)
    trace.add_argument("--steps", type=nonnegative, default=16)
    subs.add_parser("demo", help="run the bundled shift-log example")
    args = parser.parse_args()
    if args.command == "demo":
        original = EXAMPLE.read_bytes()
        frame = pack(original)
        if unpack(frame) != original:
            raise ValueError("demonstration round trip failed")
        toy = EXAMPLE.with_name("bits.rns").read_bytes()
        info = report(toy, 0, 24)
        print("逆栈频码 / 三字节边流回放")
        print(f"解码首态 {info['initial_state']}；两个槽位分别对应 A、B。")
        print("位置  字节  当前状态    槽  逆映射状态  补读  下一状态")
        for row in info["transitions"]:
            print(f"{row['index']:>4}   {chr(row['symbol'])}  {row['state']:>10}  "
                  f"{row['slot']:>2}  {row['inverse']:>10}  {row['refill'] or '·':>4}  {row['next']:>10}")
        print(f"还原 {unpack(toy).decode('ascii')}，终态 {info['terminal_state']}。")
        parsed = parse(frame)
        print(f"样本 {EXAMPLE.name}：原文 {len(original)} 字节，整帧 {len(frame)} 字节。")
        print(f"固定开销 28，频率表 {len(parsed.model)*3}，边流 {len(parsed.side)} 字节。")
    elif args.command == "trace":
        data = read_limited(args.source, MAX_FRAME)
        print(json.dumps(report(data, args.start, args.steps), indent=2))
    else:
        encoding = args.command == "pack"
        data = read_limited(args.source, MAX_RAW if encoding else MAX_FRAME)
        result = pack(data, args.bits) if encoding else unpack(data)
        write_atomic(args.target, result)
        print(f"{args.command}: {len(data)} -> {len(result)} bytes")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        print(f"RNS1: {exc}", file=sys.stderr)
        sys.exit(2)
