"""Compare the official QOI archive to its companion PNGs decoded by FFmpeg."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qoi_codec import decode

DIGEST = "bd557fb208222478d9eefcae59fb473d10e047fd7a8885fcff48861f86599165"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    path = cli.parse_args().archive
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise SystemExit("archive SHA256 differs from pinned QOI test archive")
    with zipfile.ZipFile(path) as archive:
        for name in sorted(n for n in archive.namelist() if n.endswith(".qoi")):
            encoded = archive.read(name)
            png = archive.read(name[:-4] + ".png")
            header, rgba = decode(encoded)
            expected = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-frames:v", "1",
                                       "-f", "rawvideo", "-pix_fmt", "rgba", "-threads", "1", "-"],
                                      input=png, stdout=subprocess.PIPE, check=True).stdout
            if rgba != expected:
                raise ValueError(f"raster mismatch in {name}")
            print(f"{Path(name).name}: {header.width}x{header.height}, {len(encoded)} QOI bytes, "
                  f"RGBA sha256 {hashlib.sha256(rgba).hexdigest()} matches PNG", flush=True)


if __name__ == "__main__":
    main()
