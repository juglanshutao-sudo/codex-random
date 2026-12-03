"""Exercise the public CLI through ASCII streams. Pass a CLI directory to compare another revision."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CLI = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT


def exercise():
    env = {**os.environ, "PYTHONIOENCODING": "ascii"}
    results = []
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        folder = Path(tmp)
        game = folder / "game.json"
        certificate = folder / "cert.json"

        def invoke(label, args, expected_code, judge):
            proc = subprocess.run([sys.executable, "-B", str(CLI / "game.py"), *args],
                                  capture_output=True, env=env)
            stream = proc.stderr if expected_code == 2 else proc.stdout
            try:
                payload = json.loads(stream.decode("ascii"))
            except (ValueError, UnicodeError):
                payload = None
            passed = proc.returncode == expected_code and payload is not None and judge(payload)
            print(json.dumps({"case": label, "exit": proc.returncode, "expected": expected_code,
                              "passed": passed, "result": payload,
                              "stderr_tail": proc.stderr.decode("ascii", errors="replace").splitlines()[-1:]},
                             sort_keys=True))
            results.append(passed)
            return proc.stdout

        for label, name in [("unicode", "灯🌙"), ("escaped-lone-surrogate", "\ud800")]:
            vertex = {"id": name, "owner": 0, "priority": 2, "edges": [name]}
            game.write_text(json.dumps({"vertices": [vertex]}), encoding="ascii")
            generated = invoke(label + "/solve", ["solve", game], 0,
                               lambda o: o["winner"] == {name: 0} and o["move"] == {name: name})
            certificate.write_bytes(generated)
            invoke(label + "/roundtrip", ["check", game, certificate], 0, lambda o: o.get("valid") is True)
            certificate.write_text(json.dumps({"convention": "max-even", "winner": {name: 1}, "move": {}}),
                                   encoding="ascii")
            invoke(label + "/loss", ["check", game, certificate], 1,
                   lambda o: o.get("cycle") == [name, name] and o.get("valid") is False)
            game.write_text(json.dumps({"vertices": [{**vertex, "owner": 8}]}), encoding="ascii")
            invoke(label + "/format-error", ["solve", game], 2, lambda o: name in o["error"])
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(exercise())
