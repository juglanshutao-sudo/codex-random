"""Restore the selected edition's canonical WAV. Requires Python 3.9+ and FFmpeg."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import wave

from outputs import require_distinct, staged

HERE = Path(__file__).resolve().parent
MASTER = HERE / "edition" / "porcelain-hours.flac"
WAV_SHA256 = "ab74efd9d12f5796fdbb4afaf6ff884a40db8b72c4578fbfd9248b00ed1c4a66"


def restore(source, output):
    require_distinct(source, output)
    with staged(output) as temporary:
        command = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(source),
                   "-map", "0:a:0", "-f", "s24le", "-c:a", "pcm_s24le", "-"]
        with subprocess.Popen(command, stdout=subprocess.PIPE) as decoder:
            with decoder.stdout, wave.open(str(temporary), "wb") as wav:
                wav.setparams((2, 3, 48000, 0, "NONE", "not compressed"))
                while block := decoder.stdout.read(6 * 65536):
                    wav.writeframesraw(block)
            if decoder.wait() != 0:
                raise ValueError("FLAC decode failed")
        check = hashlib.sha256()
        with temporary.open("rb") as file:
            while block := file.read(1 << 20):
                check.update(block)
        if check.hexdigest() != WAV_SHA256:
            raise ValueError("decoded WAV failed the edition checksum")
    return check.hexdigest()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    try:
        print(restore(MASTER, args.output), args.output)
    except (OSError, ValueError) as exc:
        cli.exit(2, f"restore: {exc}\n")
