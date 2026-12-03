"""Compare full replay with verification of a previously extracted minimal core."""
from pathlib import Path
from statistics import median
from timeit import repeat
import json
import platform
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from check import verify
from obstruction import check_core, extract
from place import place


def encoded_size(obj):
    return len(json.dumps(obj, separators=(",", ":")).encode("ascii"))


def micros(check):
    return round(median(repeat(check, repeat=7, number=8)) * 1_000_000 / 8)


if __name__ == "__main__":
    print(f"{platform.python_implementation()} {platform.python_version()}, {platform.machine()}")
    print("All JSON sizes in compact UTF-8 bytes. Median of 7 x 8 calls, microseconds.")
    print("tail_length,full_keys,core_keys,full_log_bytes,core_bytes,full_verify_us,core_verify_us")
    for length in (32, 128, 512, 2048):
        keys = [{"id": f"k{i}", "at": [i, i + 1]} for i in range(length)]
        keys.extend([{"id": "pin", "at": [0, 0]}, {"id": "over", "at": [0, 1]}])
        obj = {"slots": length + 3, "keys": keys}
        report = place(obj)
        proof = extract(obj, report)
        wide = micros(lambda: verify(obj, report, "canonical"))
        narrow = micros(lambda: check_core(obj, proof))
        print(f"{length},{len(report['failure']['component']['keys'])},{len(proof['keys'])},"
              f"{encoded_size(report)},{encoded_size(proof)},{wide},{narrow}")
