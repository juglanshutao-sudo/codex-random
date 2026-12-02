"""Exercises the public JSON decoder with ambiguous top-level and nested keys."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    base = Path("evidence/profile.json").read_text(encoding="utf-8")
    mutations = [
        ('"models": "288"', '"models": "0", "models": "288"'),
        ('"op": "true"', '"op": "conflict", "op": "true"'),
        ('"child":', '"child": -1, "child":'),
        # JSON escape-equivalent keys must collide after decoding.
        ('"root":', '"r\\u006fot": -1, "root":'),
    ]
    with tempfile.TemporaryDirectory() as scratch:
        out = Path(scratch)/"copy.json"
        def check_report(data):
            out.write_text(data, encoding="utf-8")
            return subprocess.run([sys.executable, "component_count.py", "check",
                                   "examples/profile.cnf", str(out)], capture_output=True, text=True)
        result = check_report(base)
        assert result.returncode == 0 and json.loads(result.stdout)["models"] == "288"
        print("V1 unmodified report verified")
        for original, replacement in mutations:
            assert original in base
            result = check_report(base.replace(original, replacement, 1))
            assert result.returncode == 2 and "duplicate JSON key" in result.stderr and not result.stdout
            print(result.stderr.strip())


if __name__ == "__main__":
    main()
