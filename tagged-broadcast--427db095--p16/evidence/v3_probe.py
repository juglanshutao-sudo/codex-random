"""Exercise the public archive workflow; run from the project root."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def invoke(args, expected, display=None):
    run = subprocess.run(["python3", "-B", *args], text=True, capture_output=True)
    if run.returncode != expected:
        raise RuntimeError(run.stderr)
    print("$ python3 -B", *(display or args))
    print(run.stdout + run.stderr, end="")
    print("exit", run.returncode)


def export(source, *options):
    return subprocess.check_output(["python3", "-B", "replay.py", source, *options, "--json"],
                                   text=True)


if __name__ == "__main__":
    invoke(["audit.py", "evidence/same-register.json", "--tag", "I2"], 0)
    with TemporaryDirectory(prefix="p16-audit-") as temp:
        target = Path(temp) / "duel.json"
        target.write_text(export("examples/bus-duel.asm", "--mul", "2"))
        invoke(["audit.py", target, "--tag", "I2"], 0,
               ["audit.py", "<temporary>/duel.json", "--tag", "I2"])
        doc = json.loads(target.read_text())
        doc["timing"]["I1"]["write"], doc["timing"]["I2"]["write"] = 5, 4
        target.write_text(json.dumps(doc))
        print("mutated both write timestamps")
        invoke(["audit.py", target], 2, ["audit.py", "<temporary>/duel.json"])
        target = Path(temp) / "empty.json"
        target.write_text(export("examples/zero-cycle.asm"))
        invoke(["audit.py", target], 0, ["audit.py", "<temporary>/empty.json"])
