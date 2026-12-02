"""Public CLI quantize check against signed integer quotient and remainder."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODES = ("up","down","floor","ceiling","half_up","half_down","half_even","05up")


def expectation(n, mode):
    cents, remainder = divmod(abs(n), 10)
    increments = {
        "up": True, "down": False, "floor": n < 0, "ceiling": n > 0,
        "half_up": remainder >= 5, "half_down": remainder > 5,
        "half_even": remainder > 5 or (remainder == 5 and cents % 2 == 1),
        "05up": cents % 10 in (0, 5)
    }
    if remainder and increments[mode]:
        cents += 1
    prefix = "-" if n < 0 else ""
    return (f"{prefix}{cents//100}.{cents%100:02}", int(n < 0), -2,
            ["Inexact","Rounded"] if remainder else ["Rounded"])


def main():
    samples = [n for n in range(-114,115) if n] + [-995,-985,985,995]
    with tempfile.TemporaryDirectory() as directory:
        program = Path(directory) / "quantize.dw"
        for mode in MODES:
            lines = [f"context rounding={mode}"]
            for n in samples:
                prefix = "-" if n < 0 else ""
                lines.append(f"r = quantize {prefix}{abs(n)//1000}.{abs(n)%1000:03} 0.01")
            program.write_text("\n".join(lines))
            result = subprocess.run([sys.executable, "-B", ROOT/"witness.py","run",program,"--json"],
                                    text=True,capture_output=True,check=True)
            report = json.loads(result.stdout)
            assert report["status"] == "complete" and len(report["steps"]) == len(lines)
            sticky = set()
            for n, step in zip(samples, report["steps"][1:]):
                value = step["result"]
                expected = expectation(n,mode)
                observed = (value["text"],value["sign"],value["exponent"],step["raised"])
                assert observed == expected, (mode,n,observed,expected)
                assert step["before"] == sorted(sticky)
                sticky.update(expected[3])
                assert step["sticky"] == sorted(sticky)
            print(f"{mode:10} {len(samples)} values and flag transitions matched")
    print(f"{len(samples)*len(MODES)} CLI quantizations checked against integer arithmetic")


if __name__ == "__main__":
    main()
