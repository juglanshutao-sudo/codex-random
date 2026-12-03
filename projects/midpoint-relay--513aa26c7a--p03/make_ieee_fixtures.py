"""Emit binary64 -> binary32 -> binary16 regression cases verified by struct."""
from fractions import Fraction
import json
from pathlib import Path
import struct
import subprocess
import sys

CLI = Path(__file__).resolve().with_name("relay.py")


def ieee_bytes(fmt, value):
    return "0x" + struct.pack(">" + fmt, value).hex()


def main():
    g, p, q = 48, 11, 24
    denominator = 1 << g
    target_step = denominator >> (p - 1)
    radius = (denominator >> (q - 1)) // 2
    for cell in (0, 1, 512, 1023):
        midpoint = denominator + cell * target_step + target_step // 2
        for offset in (-radius - 1, -radius, -1, 0, 1, radius, radius + 1):
            x = Fraction(midpoint + offset, denominator)
            command = [sys.executable, "-B", str(CLI), "locate", "--grid-bits", str(g),
                       "--q", str(q), "--p", str(p), "--x", str(x)]
            result = json.loads(subprocess.check_output(command))
            query = result["query"]
            source = float(x)
            if Fraction(source) != x:
                raise ArithmeticError(f"binary64 cannot represent {x}")
            middle = struct.unpack(">f", struct.pack(">f", source))[0]
            check = {"source_binary64": ieee_bytes("d", source),
                     "middle_binary32": ieee_bytes("f", source),
                     "direct_binary16": ieee_bytes("e", source),
                     "via_binary16": ieee_bytes("e", middle)}
            if check != query["ieee_hex"]:
                raise ArithmeticError(f"IEEE serialization mismatch for {x}")
            # Binary16 encodings increase by one per target ULP throughout [1, 2].
            delta = int(check["via_binary16"], 16) - int(check["direct_binary16"], 16)
            if delta != query["signed_ulp"] or bool(delta) != result["inside_interval"]:
                raise ArithmeticError(f"interval lookup disagrees with struct for {x}")
            print(json.dumps({"x": str(x), "cell": cell, "midpoint_offset_ticks": offset,
                              "signed_ulp": delta, **check}))


if __name__ == "__main__":
    main()
