#!/usr/bin/env python3
"""行接口。pack 输出二进制行；pairs 解码一条条配对。"""
import argparse
from contextlib import nullcontext
import json
import struct
import sys

U32 = struct.Struct(">I")
I64 = struct.Struct(">q")


def encode(row):
    if type(row) is not list or len(row) != 2 or type(row[1]) is not str:
        raise ValueError("expected [key, string payload]")
    key, payload = row
    if key is None:
        key = b"\x00"
    elif type(key) is int and -(2**63) <= key < 2**63:
        key = b"\x01" + I64.pack(key)
    elif type(key) is str:
        key = b"\x02" + key.encode()
    else:
        raise ValueError("key must be null, int64 or string")
    return U32.pack(len(key)) + key + payload.encode()


def pack(source, cap):
    # An explicit line bound also limits whitespace in hand-authored JSON.
    limit = 12*cap+1024
    for number, line in enumerate(iter(lambda: source.readline(limit+1), b""), start=1):
        try:
            if len(line) > limit:
                raise ValueError("JSON line exceeds envelope")
            body = encode(json.loads(line.decode("utf-8")))
            if len(body) > cap:
                raise ValueError("row exceeds record limit")
            sys.stdout.buffer.write(U32.pack(len(body)))
            sys.stdout.buffer.write(body)
        except (ValueError, OverflowError, RecursionError) as exc:
            raise ValueError(f"line {number}: {exc}") from exc


def read_row(source, cap):
    head = source.read(4)
    if not head:
        return None
    if len(head) != 4:
        raise ValueError("truncated frame header")
    n, = U32.unpack(head)
    if not 5 <= n <= cap:
        raise ValueError("bad frame size")
    body = source.read(n)
    if len(body) != n:
        raise ValueError("truncated row")
    k, = U32.unpack_from(body)
    if not 1 <= k <= n-4:
        raise ValueError("bad key size")
    tag = body[4]
    if tag == 1 and k == 9:
        key, = I64.unpack_from(body, 5)
    elif tag == 2:
        key = body[5:4+k].decode()
    else:
        raise ValueError("invalid join result key")
    return key, body[4+k:].decode()


def pairs(source, cap):
    while (left := read_row(source, cap)) is not None:
        right = read_row(source, cap)
        if right is None or left[0] != right[0]:
            raise ValueError("incomplete or mismatched pair")
        print(json.dumps([left[0], left[1], right[1]], ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["pack", "pairs"])
    parser.add_argument("path", help="文件名，或 - 表示标准输入")
    parser.add_argument("--record-max", type=int, default=65536)
    args = parser.parse_args()
    if not 5 <= args.record_max <= (1 << 30):
        parser.error("record-max must be between 5 and 2^30")
    context = nullcontext(sys.stdin.buffer) if args.path == "-" else open(args.path, "rb")
    with context as source:
        (pack if args.operation == "pack" else pairs)(source,args.record_max)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(f"rows: {error}")
