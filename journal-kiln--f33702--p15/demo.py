"""Run the inventory exercise on a new temporary journal with separate CLI processes."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def main():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "inventory.jk"
        def cli(action, *args, code=0):
            cmd = [sys.executable, "-B", str(ROOT / "kiln.py"), action, str(path), *args]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != code:
                raise RuntimeError((cmd, result.returncode, result.stderr))
            obj = json.loads(result.stdout)
            print(action, json.dumps(obj, ensure_ascii=False, sort_keys=True))
            return obj
        cli("append", str(ROOT / "examples/receive.json"))
        cli("append", str(ROOT / "examples/fire.json"))
        with path.open("r+b") as source:
            source.truncate(path.stat().st_size - 1)
        torn = cli("inspect", code=3)
        if torn["state"] != {"clay": "42 kg", "glaze": "blue"}:
            raise AssertionError(torn)
        cli("repair")
        cli("append", str(ROOT / "examples/fire.json"))
        cli("compact")
        final = cli("inspect")
        if final["state"] != {"clay": "30 kg", "firing/温度": "980 °C"}:
            raise AssertionError(final)


if __name__ == "__main__":
    main()
