"""Exercise two reviewers' large legitimate requests and the parser's digit guard."""
import argparse
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def check(output=None):
    if output is not None:
        output.mkdir(parents=True, exist_ok=True)
    script = Path(__file__).with_name("loadmix.py")
    template = json.loads((script.parent / "examples/reversal.json").read_text())
    print(f"Python {sys.version.split()[0]}; input digit cap {getattr(sys, 'get_int_max_str_digits', lambda: 'n/a')()}")
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "case.json"
        for name, overrides in [
            ("method", {"light": "0.1234567890123456", "heavy": "0.8765432109876543"}),
            ("replay", {"light": "1/1000000007", "heavy": "3/1000000007", "old_mix": "1/2", "new_mix": "1/2"}),
        ]:
            path.write_text(json.dumps(template | overrides))
            cmd = [sys.executable, "-B", str(script), "inspect", str(path), "--n", "256"]
            raw = subprocess.check_output(cmd)
            if output is not None:
                (output / f"{name}.json").write_bytes(raw)
            laws = json.loads(raw)["sampling"]["probabilities"]
            print(f"{name}: n=256 bytes={len(raw)} sha256={sha256(raw).hexdigest()}")
            for method, law in laws.items():
                # Decimal parses trusted output exactly, including strings above CPython's int cap.
                probabilities = []
                for value in law.values():
                    numerator, denominator = value.split("/")
                    probabilities.append(Fraction(int(Decimal(numerator)), int(Decimal(denominator))))
                assert all(0 <= p <= 1 for p in probabilities) and sum(probabilities) == 1
                print(f"  {method}: three valid probabilities; exact sum 1")
        cap = getattr(sys, "get_int_max_str_digits", lambda: 0)()
        if cap:
            path.write_text(json.dumps(template | {"light": "1/" + "9" * (cap + 1)}))
            error = subprocess.run([sys.executable, "-B", str(script), "inspect", str(path)],
                                   capture_output=True)
            assert error.returncode == 2 and not error.stdout
            print(f"over-limit input: exit={error.returncode}, no stdout")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="save both complete CLI responses")
    check(parser.parse_args().output)
