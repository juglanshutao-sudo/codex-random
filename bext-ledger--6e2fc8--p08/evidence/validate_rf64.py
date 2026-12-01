"""Exercise a real 64-bit data length using a temporary sparse RF64 and FFmpeg."""
import csv
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def check():
    with TemporaryDirectory() as temp:
        path = Path(temp) / "accession.wav"
        cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", ROOT / "examples/pier/deposit/bell.wav",
               "-map", "0:a:0", "-c", "copy", "-map_metadata", "0", "-bitexact", "-rf64", "always",
               "-write_bext", "1", "-metadata", "originator_reference=RF64-001", path]
        subprocess.run(cmd, check=True)
        small = path.read_bytes()
        assert small[:4] == b"RF64" and small[12:16] == b"ds64"
        pos = small.index(b"data\xff\xff\xff\xff") + 8
        assert len(small) - pos == 2000
        length = 2**32 + 2
        with path.open("r+b") as f:
            f.seek(20)
            f.write(struct.pack("<QQQ", pos + length - 8, length, length // 2))
            f.truncate(pos + length)
        row = next(csv.DictReader(io.StringIO(subprocess.check_output(
            [sys.executable, ROOT / "ledger.py", "snapshot", temp], text=True))))
        independent = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0",
                                              "-c", "copy", "-f", "hash", "-hash", "sha256", "-"],
                                             text=True).strip().split("=")[1]
        assert row["pcm_sha256"] == independent and int(row["pcm_bytes"]) == length
        print(json.dumps({"method": "FFmpeg muxed RF64; sparse zero extension after 2000 original bytes",
                          "payload_size": length, "sample_frames": length // 2, "logical_size": path.stat().st_size,
                          "small_source_sha256": hashlib.sha256(small).hexdigest(),
                          "ffmpeg_copy_sha256": independent, "ledger_row": row}, indent=2))


if __name__ == "__main__":
    check()
