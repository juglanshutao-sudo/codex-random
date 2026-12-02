"""Known modulo-only alias: intentionally exits 1 unless --demonstrate."""
import json
import sys


def main():
    space, window, lifetime = 8, 4, 100
    base = 0
    delivered = bytearray()
    arrivals = [(i + 1, i, bytes([i])) for i in range(8)]
    arrivals += [(9, 0, b"\x00"), (10, 0, b"\x08")]
    for tick, seq, payload in arrivals:
        if (seq - base) % space < window and seq == base:
            delivered.extend(payload)
            base = (base + 1) % space
    expected = bytes(range(9))
    print(json.dumps({"space": space, "window": window, "lifetime": lifetime,
                      "late_duplicate_tick": 9, "expected_hex": expected.hex(),
                      "actual_hex": delivered.hex(), "alias_observed": delivered != expected},
                     sort_keys=True), flush=True)
    if "--demonstrate" not in sys.argv:
        assert delivered == expected, "old seq=0 payload aliased the next cycle despite W=M/2"


if __name__ == "__main__":
    main()
