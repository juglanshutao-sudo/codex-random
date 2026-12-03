"""File CLI for the RNS1 laboratory."""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import sys
import tempfile

from rans import ENTRY, HEADER, WORD, LOW, MAX_FRAME, MAX_RAW, decode, pack, parse, unpack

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


def cost(frame, raw):
    counts = Counter(raw)
    n = len(raw)
    empirical = math.fsum(c * math.log2(n / c) for c in counts.values())
    ideal = math.fsum(c * math.log2((1 << frame.bits) / frame.model[s][1])
                      for s, c in counts.items())
    state_growth = math.log2(frame.state / LOW)
    side = 8 * len(frame.side)
    wire = dict(header_excluding_state=(HEADER.size - WORD.size) * 8,
                decoder_initial_state=WORD.size * 8, model=len(frame.model) * ENTRY.size * 8,
                side=side, checksums=2 * WORD.size * 8)
    return dict(wire_bits=wire, frame_bits=sum(wire.values()), original_bits=8 * n,
                empirical_zero_order_bits=empirical,
                empirical_bits_per_symbol=empirical / n if n else None,
                model_ideal_bits=ideal, model_excess_bits=ideal - empirical,
                state_growth_bits=state_growth, effective_coder_bits=side + state_growth,
                coder_minus_ideal_bits=side + state_growth - ideal)


def report(data, start, steps, direction="decode"):
    frame = parse(data)
    rows = []
    raw = decode(frame, rows.append, start, steps)
    stop = min(start + steps, frame.size)
    first = min(start, frame.size)
    if start > frame.size:
        status = "past_end"
    elif steps == 0:
        status = "summary"
    elif start == frame.size:
        status = "at_end"
    elif stop < start + steps:
        status = "clipped"
    else:
        status = "full"
    window = dict(requested_start=start, requested_steps=steps, start=first, stop=stop,
                  returned=len(rows), status=status, direction=direction)
    if direction == "encode":
        rows = [dict(index=r["index"], symbol=r["symbol"], state=r["next"],
                     base=r["base"], freq=r["freq"], side_offset=r["side_offset"],
                     emit=bytes.fromhex(r["refill"])[::-1].hex(), reduced=r["inverse"],
                     next=r["state"]) for r in reversed(rows)]
    return dict(format="RNS1", frame_bytes=len(data), decoded_bytes=len(raw),
                bits=frame.bits, initial_state=frame.state, terminal_state=LOW,
                side_bytes=len(frame.side), raw_crc32=f"{frame.raw_crc:08x}",
                model=[dict(symbol=s, base=b, freq=f) for s, (b, f) in frame.model.items()],
                window=window, cost=cost(frame, raw), transitions=rows)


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
    trace.add_argument("--start", type=nonnegative, default=0, help="first original byte index (zero based)")
    trace.add_argument("--steps", type=nonnegative, default=16, help="requested number of original byte indices")
    trace.add_argument("--direction", choices=["decode", "encode"], default="decode",
                       help="show decode transitions or inverse encoder pushes in the same window")
    costs = subs.add_parser("cost", help="explain actual frame bits and ideal statistical costs")
    costs.add_argument("source", type=Path)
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
        print("精度  模型位  状态位  边流位  整帧位  经验信息位  模型理想位  状态增量位")
        for bits in (7, 9, 12, 15):
            sample = parse(pack(original, bits))
            c = cost(sample, original)
            wire = c["wire_bits"]
            print(f"{bits:>4}  {wire['model']:>6}  {wire['decoder_initial_state']:>6}  "
                  f"{wire['side']:>6}  {c['frame_bits']:>6}  {c['empirical_zero_order_bits']:>10.3f}  "
                  f"{c['model_ideal_bits']:>10.3f}  {c['state_growth_bits']:>10.3f}")
    elif args.command == "cost":
        frame = parse(read_limited(args.source, MAX_FRAME))
        print(json.dumps(cost(frame, decode(frame)), indent=2))
    elif args.command == "trace":
        data = read_limited(args.source, MAX_FRAME)
        print(json.dumps(report(data, args.start, args.steps, args.direction), indent=2))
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
