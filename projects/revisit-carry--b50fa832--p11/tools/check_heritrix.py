"""Run interoperability checks on the pinned IIPC Heritrix sample pairs."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
from urllib.request import urlopen
from warcio.archiveiterator import ArchiveIterator

ROOT = Path(__file__).resolve().parents[1]
BASE = ("https://raw.githubusercontent.com/iipc/warc-specifications/"
        "2410876b6159911d381a5649c07de8c2cc52f23e/specifications/warc-deduplication/samples/")
SAMPLES = {
    "20130729-heritrix-original.warc.gz": "1916f44fab388109977ff12bd0f0432e1909470d779b2062bea17267b6791c15",
    "20130729-heritrix-revisit-with-http-headers.warc.gz": "3e34b12e0a91c13dbc126eba2b5df1fde61e989e6b7baebf4fa2d7522425b63a",
    "20141129-heritrix-original.warc.gz": "9bbd62a2eecb198d75d3f1de760988c41a8629b586be89593855317d6f11d7fe",
    "20141129-heritrix-revisit-with-http-headers-and-new-warc-headers.warc.gz": "e800dd79c8f765b1e83e4264c28dd7129999cf5ebb4aab7fcf9f4b52d5a0d829",
}


def read_warcio(path):
    rows = []
    with path.open("rb") as stream:
        for rec in ArchiveIterator(stream):
            rows.append((rec.rec_headers.get_header("WARC-Record-ID"), rec.rec_type,
                         rec.http_headers.to_bytes() if rec.http_headers else b"", rec.raw_stream.read()))
    return rows


def cli(*args, expect=0):
    result = subprocess.run([sys.executable, ROOT / "revisitcarry.py", *args],
                            capture_output=True, text=True)
    if result.returncode != expect:
        raise RuntimeError(result.stdout + result.stderr)


def check(dirpath, fetch):
    dirpath.mkdir(parents=True, exist_ok=True)
    for name, checksum in SAMPLES.items():
        path = dirpath / name
        if fetch and not path.exists():
            with urlopen(BASE + name, timeout=30) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != checksum:
                raise ValueError(f"download checksum differs for {name}")
            path.write_bytes(data)
        if hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
            raise ValueError(f"source checksum differs for {name}")

    for year, method in [("2013", "prior-target-digest"), ("2014", "target-date-digest")]:
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            original, revisit = sorted(dirpath / f for f in SAMPLES if f.startswith(year))
            source, = read_warcio(original)
            seed, = read_warcio(revisit)
            (work / "seeds").write_text(seed[0] + "\n")
            out = work / "bundle"
            cli("export", "--seeds", work / "seeds", "--out", out, revisit, original)
            manifest = json.loads((out / "manifest.json").read_bytes())
            assert manifest["edges"] == [{"from": seed[0], "to": source[0], "method": method}]
            cli("verify", out)
            archive = out / "subset.warc.gz"
            assert sorted(read_warcio(archive)) == sorted([seed, source])
            cli("payload", out, "--id", seed[0], "--out", work / "body")
            assert (work / "body").read_bytes() == source[3]
            cli("export", "--seeds", work / "seeds", "--out", work / "second", archive)
            assert archive.read_bytes() == (work / "second/subset.warc.gz").read_bytes()
            cli("export", "--seeds", work / "seeds", "--out", work / "missing", revisit, expect=2)
            assert not (work / "missing/subset.warc.gz").exists()
            print(json.dumps({"sample": year, "method": method, "seed": seed[0], "origin": source[0],
                              "members": len(manifest["records"]), "body_bytes": len(source[3]),
                              "body_sha256": hashlib.sha256(source[3]).hexdigest(),
                              "warcio_header_and_body_match": True, "byte_identical_reexport": True,
                              "origin_removed_exit": 2}, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample_directory", type=Path)
    parser.add_argument("--fetch", action="store_true", help="download missing samples from the pinned IIPC repository")
    opts = parser.parse_args()
    check(opts.sample_directory, opts.fetch)
