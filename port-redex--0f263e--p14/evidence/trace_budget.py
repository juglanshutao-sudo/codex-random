"""Exercise the actual trace byte cap through both entry points."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    width = 16
    ports = ["p" + str(i) for i in range(2 * width)]
    net_wires = [["a:0", "b:0"]]
    rhs_wires = [["nextA:0", "nextB:0"]]
    for i in range(1, width+1):
        net_wires.extend([[f"a:{i}", "@" + ports[i-1]], [f"b:{i}", "@" + ports[i-1+width]]])
        rhs_wires.extend([[f"L:{i}", f"nextA:{i}"], [f"R:{i}", f"nextB:{i}"]])
    problem = {"agents": {"A":width,"B":width}, "net":{"interface": ports, "nodes":{"a":"A","b":"B"},
               "wires":net_wires}, "rules":[{"pair":["A","B"],"nodes":{"nextA":"A","nextB":"B"},
               "wires":rhs_wires}]}
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder)/"repeat.json"
        source.write_text(json.dumps(problem))
        saved = Path(folder)/"record.json"
        cli = [sys.executable, "-B", str(ROOT/"port_redex.py")]
        with saved.open("w") as output:
            subprocess.run([*cli, str(source), "--steps", "10000"], stdout=output, check=True)
        replay = json.loads(subprocess.check_output([*cli, "replay", str(saved)]))
        print("status", replay["status"])
        print("verified steps", replay["verified_steps"])
        print("nodes, interface, circles", len(replay["net"]["nodes"]), len(replay["net"]["interface"]),
              replay["net"]["loops"])
        assert replay["status"] == "trace-limit" and 0 < replay["verified_steps"] < 10000
        assert len(replay["net"]["nodes"]) == 2 and len(replay["net"]["interface"]) == 32


if __name__ == "__main__":
    main()
