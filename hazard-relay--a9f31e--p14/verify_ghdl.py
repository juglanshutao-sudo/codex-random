"""Compare the original reconvergent fixture to a separately expressed VHDL model."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from verify_vcd import edges

BASE = Path(__file__).resolve().parent


def main():
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        version = subprocess.check_output(["ghdl", "--version"], text=True).splitlines()[0]
        print(version)
        subprocess.run(["ghdl", "-a", "--std=08", BASE / "examples/reconvergent.vhd"], cwd=work, check=True)
        subprocess.run(["ghdl", "-e", "--std=08", "reconvergent"], cwd=work, check=True)
        for delay in (1, 2, 3, 4, 6):
            subprocess.run(["ghdl", "-r", "--std=08", "reconvergent", f"-ginv_ns={delay}",
                            "--vcd=reference.vcd", "--stop-time=40ns"], cwd=work, check=True)
            subprocess.run([sys.executable, "-B", BASE / "hazard.py", BASE / "examples/reconvergent.json",
                            "--delay", f"inv={delay}", "--vcd", work/"observed.vcd"],
                           cwd=work, check=True, stdout=subprocess.DEVNULL)
            text = (work/"reference.vcd").read_text()
            match = re.search(r"\$timescale\s+1\s*(fs|ps|ns)\s+\$end", text)
            if not match:
                raise ValueError("unsupported GHDL timescale")
            factor = {"fs": 1000000, "ps": 1000, "ns": 1}[match[1]]
            actual = edges((work/"observed.vcd").read_text())
            expected = {n: [(t*factor, v) for t, v in changes] for n, changes in actual.items()}
            reference = edges(text)
            if expected != reference:
                raise AssertionError((delay, expected, reference))
            print(json.dumps({"inverter_delay_ns": delay, "all_8_wire_events_match": True,
                              "transport_ns": actual["out_t"], "inertial_ns": actual["out_i"]}))


if __name__ == "__main__":
    main()
