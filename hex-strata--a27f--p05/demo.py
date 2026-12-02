"""Run the complete example without overwriting any existing archive."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import zipfile


def main():
    root = Path(__file__).resolve().parent
    command = [sys.executable, "-B", str(root / "hexstrata.py")]
    inputs = [str(root / "examples" / s) for s in ("calibration.hex","revision.hex")]
    window = ["--start","0x10000","--end","0x10006"]
    def run(*args, check=True):
        return subprocess.run(command + list(args), check=check, capture_output=True, text=True)

    print("Inspect the six-byte calibration window")
    rows = [json.loads(s) for s in run("inspect",*inputs,*window).stdout.splitlines()]
    for r in rows:
        if r["type"] == "range":
            print(f'  [0x{r["start"]:08X}, 0x{r["end"]:08X})  {r["state"]}')
        elif r["type"] == "conflict":
            print("    " + " / ".join(f'input {file} line {line} byte {offset} = {value:02X}'
                                     for file,line,offset,value in r["offers"]))
    with tempfile.TemporaryDirectory() as temp:
        for policy in ("error","first","last"):
            path = Path(temp) / f"{policy}.zip"
            result = run("export",*inputs,*window,"--output",str(path),"--policy",policy,
                         "--fill","0x2e",check=False)
            if policy == "error":
                assert result.returncode == 2 and not path.exists(), result
                print("error:",result.stderr.strip())
                continue
            result.check_returncode()
            with zipfile.ZipFile(path) as package:
                image = package.read("image.bin")
                manifest = package.read("audit.jsonl").splitlines()
            assert image == {"first":b"ABC..M", "last":b"ABX..M"}[policy]
            print(f"{policy:5}: {image.hex(' ')}  SHA-256 {json.loads(manifest[-1])['image_sha256']}")


if __name__ == "__main__":
    main()
