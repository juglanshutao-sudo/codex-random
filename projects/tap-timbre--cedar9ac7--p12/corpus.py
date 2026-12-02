"""Retrieve the pinned real recordings and the corresponding human strike annotations."""
import argparse
import concurrent.futures
import csv
import io
import hashlib
import tempfile
import wave
from pathlib import Path
import subprocess
import urllib.request
import zipfile

BASE = Path(__file__).resolve().parent
ZIP = "https://web.eecs.umich.edu/~ahowens/vis/vis-data-256.zip"


class RemoteZip(io.RawIOBase):
    """Read only the central directory and requested members from the author's 20 GB ZIP."""

    def __init__(self):
        with urllib.request.urlopen(urllib.request.Request(ZIP, method="HEAD"), timeout=30) as r:
            self.size = int(r.headers["Content-Length"])
        self.pos = 0

    def seek(self, n, whence=0):
        self.pos = (0, self.pos, self.size)[whence] + n
        return self.pos

    def tell(self):
        return self.pos

    def read(self, n=-1):
        n = self.size - self.pos if n == -1 else min(n, self.size - self.pos)
        if n <= 0:
            return b""
        if n > 8_000_000:
            raise ValueError("unexpectedly large archive read")
        request = urllib.request.Request(ZIP, headers={"Range": f"bytes={self.pos}-{self.pos+n-1}"})
        with urllib.request.urlopen(request, timeout=30) as r:
            if r.status != 206:
                raise ValueError("server must support HTTP byte ranges")
            data = r.read(n)
        self.pos += len(data)
        return data


def pcm_digest(path):
    digest = hashlib.sha256()
    with wave.open(str(path), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 16000):
            raise ValueError(f"unexpected WAV format: {path}")
        while block := wav.readframes(65536):
            digest.update(block)
    return digest.hexdigest()


def restore_audio(out, row, expected):
    wav = out / (row["id"] + ".wav")
    if wav.exists() and pcm_digest(wav) == expected:
        return
    with tempfile.TemporaryDirectory(dir=out) as folder:
        preview = Path(folder) / "preview.mp4"
        decoded = Path(folder) / "decoded.wav"
        with urllib.request.urlopen(row["url"], timeout=45) as response, preview.open("wb") as dest:
            while block := response.read(65536):
                dest.write(block)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(preview), "-ac", "1", "-ar", "16000",
                        "-c:a", "pcm_s16le", str(decoded)], check=True)
        if pcm_digest(decoded) != expected:
            raise ValueError(f"PCM digest mismatch for {row['id']}; cached file was not replaced")
        decoded.replace(wav)


def fetch(out, only=None):
    out.mkdir(parents=True, exist_ok=True)
    with (BASE / "data/sources.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    with (BASE / "data/digests.csv").open() as stream:
        digests = {r["recording"]: r for r in csv.DictReader(stream)}

    if only:
        row = next((r for r in rows if r["id"] == only), None)
        if row is None:
            raise ValueError(f"unknown source ID {only}")
        restore_audio(out, row, digests[only]["pcm16le_mono_16000_sha256"])
        return

    missing = []
    for row in rows:
        sid = row["id"]
        dest = out / (sid + ".txt")
        if not dest.exists() or hashlib.sha256(dest.read_bytes()).hexdigest() != digests[sid]["author_annotation_sha256"]:
            missing.append(sid)
    if missing:
        with zipfile.ZipFile(RemoteZip()) as archive, tempfile.TemporaryDirectory(dir=out) as folder:
            for sid in missing:
                content = archive.read(f"vis-data-256/{sid}_times.txt")
                if hashlib.sha256(content).hexdigest() != digests[sid]["author_annotation_sha256"]:
                    raise ValueError(f"annotation digest mismatch for {sid}")
                tmp = Path(folder) / (sid + ".txt")
                tmp.write_bytes(content)
                tmp.replace(out / tmp.name)

    def download(row):
        restore_audio(out, row, digests[row["id"]]["pcm16le_mono_16000_sha256"])
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(download, rows))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--only", help="restore one verified preview for listening, using the event index shipped with this project")
    args = parser.parse_args()
    fetch(args.cache, args.only)
