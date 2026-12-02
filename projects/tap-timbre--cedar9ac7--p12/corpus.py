"""Retrieve the pinned real recordings and the corresponding human strike annotations."""
import argparse
import concurrent.futures
import csv
import io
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


def fetch(out, only=None):
    out.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader((BASE / "data/sources.csv").open()))
    if only:
        rows = [r for r in rows if r["id"] == only]
        if not rows:
            raise ValueError(f"unknown source ID {only}")
    with zipfile.ZipFile(RemoteZip()) as archive:
        for row in rows:
            sid = row["id"]
            dest = out / (sid + ".txt")
            if not dest.exists():
                dest.write_bytes(archive.read(f"vis-data-256/{sid}_times.txt"))
    def download(row):
        wav = out / (row["id"] + ".wav")
        if wav.exists():
            return
        tmp = wav.with_suffix(".mp4.part")
        with urllib.request.urlopen(row["url"], timeout=45) as r:
            with tmp.open("wb") as f:
                while block := r.read(65536):
                    f.write(block)
        decoded = wav.with_suffix(".part.wav")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(tmp), "-ac", "1", "-ar", "16000", str(decoded)], check=True)
        decoded.replace(wav)
        tmp.unlink()
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(download, rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--only", help="download one recording by its source ID")
    args = parser.parse_args()
    fetch(args.cache, args.only)
