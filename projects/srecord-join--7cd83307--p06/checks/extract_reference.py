"""Use GNU BFD to independently extract the bytes of the shipped canonical join."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = b"BOOTv1\x00\xff" + bytes(8) + b"APPDATA!"


def run():
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp) / "new.s19"
        raw = Path(tmp) / "new.bin"
        subprocess.run(["python3", "mosaic.py", "examples/loader.s19", "examples/app.s19",
                        "-o", image], cwd=ROOT, check=True, capture_output=True)
        assert image.read_bytes() == (ROOT / "evidence/joined.s19").read_bytes()
        subprocess.run(["objcopy", "-I", "srec", "-O", "binary", image, raw], check=True)
        extracted = raw.read_bytes()
        assert extracted == EXPECTED
        return {"tool": subprocess.check_output(["objcopy", "--version"], text=True).splitlines()[0],
                "command": "objcopy -I srec -O binary new.s19 new.bin", "first_address": "0x00001000",
                "bytes": len(extracted), "hex": extracted.hex(" "), "sha256": hashlib.sha256(extracted).hexdigest(),
                "gap": "0x1008..0x100F reads as zero in the dense binary, absent from the S-records"}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
