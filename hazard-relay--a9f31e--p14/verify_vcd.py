"""Test the demo with the converter and decoder shipped by GTKWave (optional)."""
import subprocess
import tempfile
from pathlib import Path


def edges(text):
    ids = {}
    result = {}
    t = None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("$var "):
            _, _, width, symbol, name, _ = line.split()
            assert width == "1"
            ids[symbol] = name
            result[name] = []
        elif line.startswith("#"):
            t = int(line[1:])
        elif t is not None and line.startswith(("0", "1")):
            result[ids[line[1:]]].append((t, int(line[0])))
    return result


def main():
    root = Path(__file__).resolve().parent
    path = root / "evidence/reconvergent.vcd"
    with tempfile.TemporaryDirectory() as temp:
        binary = Path(temp) / "wave.fst"
        subprocess.run(["vcd2fst", str(path), str(binary)], check=True)
        recovered = subprocess.check_output(["fst2vcd", str(binary)], text=True)
    expected, actual = edges(path.read_text()), edges(recovered)
    assert len(expected) == 8 and expected == actual
    assert actual["out_t"] == [(0, 1), (14, 0), (16, 1)]
    assert actual["out_i"] == [(0, 1)]
    print("GTKWave VCD -> FST -> VCD: all 8 named scalar waveforms identical.")
    for name in sorted(actual):
        print(f"{name:6} {actual[name]}")


if __name__ == "__main__":
    main()
