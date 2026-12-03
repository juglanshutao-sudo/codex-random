"""Command-line entry point for Frame Duet."""
import argparse
from contextlib import nullcontext
import os
import tempfile
import itertools
import json
from pathlib import Path
import sys

from schema import compile_schema, generate, load_json, unique
from wire_runtime import Decoder, WireError, encode_record, iter_stream


def exactly_one(ir, raw):
    stream = Decoder(ir)
    frames = []
    try:
        frames.extend(stream.feed(raw))
        stream.finish()
    except WireError as e:
        frames.extend(e.completed)
        return {"ok": False, "frames": frames, "error": e.diagnostic}
    if len(frames) != 1:
        return {"ok": False, "frames": frames, "error": {"code": "frame-count", "count": len(frames),
                                       "path": "$", "offset": frames[0]["end"] if frames else 0}}
    return {"ok": True, "frames": frames, "frame": frames[0]}


def compare(old, new, alphabet, limit, budget):
    if not alphabet or len(set(alphabet)) != len(alphabet):
        raise ValueError("alphabet must contain unique bytes")
    if not 0 <= limit <= 32 or not 1 <= budget <= 10000000:
        raise ValueError("max-bytes must be 0..32 and budget 1..10000000")
    order = sorted(alphabet)
    result = dict(alphabet=bytes(order).hex(), max_bytes=limit, budget=budget, tested=0)
    for n in range(limit + 1):
        for candidate in itertools.product(order, repeat=n):
            if result["tested"] >= budget:
                return dict(result, status="incomplete", next_hex=bytes(candidate).hex())
            raw = bytes(candidate)
            result["tested"] += 1
            left = exactly_one(old, raw)
            if left["ok"]:
                right = exactly_one(new, raw)
                if not right["ok"]:
                    return dict(result, status="witness", hex=raw.hex(), old=left, new=right)
    return dict(result, status="exhausted-within-bound")


def byte_input(path):
    return nullcontext(sys.stdin.buffer) if path == "-" else open(path, "rb")


def encode_lines(ir, input_path, output_path):
    """Commit the destination only once every JSON Lines record has validated."""
    dest = Path(output_path)
    temporary = None
    count = size = 0
    try:
        with byte_input(input_path) as src, tempfile.NamedTemporaryFile(
                dir=dest.parent, prefix=".frame-duet-", delete=False) as target:
            temporary = target.name
            for line_no, line in enumerate(src, 1):
                try:
                    record = json.loads(line.decode("utf-8"), object_pairs_hook=unique)
                    raw = encode_record(ir, record)
                except (ValueError, RecursionError) as error:
                    raise ValueError(f"JSONL line {line_no}: {error}") from error
                target.write(raw)
                count += 1
                size += len(raw)
        os.replace(temporary, dest)
        temporary = None
    finally:
        if temporary is not None:
            Path(temporary).unlink(missing_ok=True)
    return {"frames": count, "bytes": size}


def main(argv=None):
    parser = argparse.ArgumentParser(description="双向帧谱 · bounded binary format compiler")
    commands = parser.add_subparsers(dest="cmd", required=True)
    comp = commands.add_parser("compile", help="emit a standalone Python module")
    comp.add_argument("schema")
    comp.add_argument("output")
    inspect = commands.add_parser("inspect", help="read a stream in fixed-size chunks")
    inspect.add_argument("schema")
    inspect.add_argument("input")
    inspect.add_argument("--chunk", type=int, default=4096)
    inspect.add_argument("--jsonl", action="store_true", help="flush one record per line as it completes; input - reads stdin")
    inspect.add_argument("--values", action="store_true", help="editable JSON array without trace")
    enc = commands.add_parser("encode", help="write a stream from a JSON array")
    enc.add_argument("schema")
    enc.add_argument("values")
    enc.add_argument("output")
    enc.add_argument("--jsonl", action="store_true", help="read one object per UTF-8 line; input - reads stdin")
    cmp = commands.add_parser("compare", help="find shortest old-readable, new-unreadable single record")
    cmp.add_argument("old")
    cmp.add_argument("new")
    cmp.add_argument("--alphabet", required=True, help="concatenated hex pairs")
    cmp.add_argument("--max-bytes", type=int, required=True)
    cmp.add_argument("--budget", type=int, default=50000)
    args = parser.parse_args(argv)
    if args.cmd == "compare":
        left = compile_schema(load_json(args.old))[0]
        right = compile_schema(load_json(args.new))[0]
        result = compare(left, right, bytes.fromhex(args.alphabet), args.max_bytes, args.budget)
    elif args.cmd == "compile":
        result = generate(load_json(args.schema), args.output)
    else:
        ir, _ = compile_schema(load_json(args.schema))
        if args.cmd == "inspect":
            with byte_input(args.input) as src:
                frames = iter_stream(ir, src, args.chunk)
                rows = (fr["value"] for fr in frames) if args.values else frames
                if args.jsonl:
                    for row in rows:
                        print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), flush=True)
                    return 0
                result = list(rows)
        elif args.jsonl:
            result = encode_lines(ir, args.values, args.output)
        else:
            values = load_json(args.values)
            if not isinstance(values, list):
                raise ValueError("values must be a JSON array")
            raw = b"".join(encode_record(ir, v) for v in values)
            Path(args.output).write_bytes(raw)
            result = {"frames": len(values), "bytes": len(raw)}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 2 if args.cmd == "compare" and result["status"] == "incomplete" else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as error:
        print(json.dumps(getattr(error, "diagnostic", {"error": str(error)}), ensure_ascii=False),
              file=sys.stderr)
        sys.exit(1)
