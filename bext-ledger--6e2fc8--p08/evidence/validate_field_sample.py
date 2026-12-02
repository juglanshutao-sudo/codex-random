"""Reenact receipt of the pinned FADGI Tascam sample in an isolated directory."""
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

APP = Path(__file__).resolve().parents[1] / "ledger.py"
SOURCE_SHA = "6c22a568e9de54b662fbc31c48745d13745fa3401bcda7c10ce0372516e92a20"


def run(args, code=0):
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode != code:
        raise RuntimeError(f"{args[1:]}: code {result.returncode}: {result.stderr}")
    return result.stdout, result.stderr


def validate(source):
    sha = hashlib.sha256(source.read_bytes()).hexdigest()
    assert sha == SOURCE_SHA, "fixture is not the published sample"
    field = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", source])[0])
    digest = run(["ffmpeg", "-v", "error", "-i", source, "-map", "0:a:0", "-c", "copy",
                  "-f", "hash", "-hash", "sha256", "-"])[0].strip().split("=")[1]
    media = json.loads(run(["mediainfo", "--Output=JSON", source])[0])["media"]["track"]
    with TemporaryDirectory() as temp:
        base = Path(temp)
        deposit = base / "deposit"
        delivery = base / "delivery"
        deposit.mkdir()
        delivery.mkdir()
        sender = deposit / source.name
        receiver = delivery / "renamed-master.wav"
        shutil.copyfile(source, sender)
        empty, diagnostic = run([sys.executable, APP, "snapshot", deposit], 2)
        assert not empty and "empty originator reference" in diagnostic
        # This particular published sample starts with bext. Accession a COPY.
        with sender.open("r+b") as f:
            f.seek(12)
            assert f.read(4) == b"bext"
            assert struct.unpack("<I", f.read(4))[0] >= 602
            f.seek(20 + 288)
            assert not any(f.read(32))
            f.seek(20 + 288)
            f.write(b"DEMO-ACCESSION-FADGI-0003".ljust(32, b"\0"))
        ledger, _ = run([sys.executable, APP, "snapshot", deposit])
        import csv
        import io
        row = next(csv.DictReader(io.StringIO(ledger)))
        assert row["pcm_sha256"] == digest
        assert int(row["sample_rate"]) == int(media[1]["SamplingRate"]) == int(field["streams"][0]["sample_rate"])
        assert row["description"] == field["format"]["tags"]["comment"]
        assert int(row["channels"]) == int(media[1]["Channels"])
        assert int(row["bits_per_sample"]) == int(media[1]["BitDepth"])
        catalog = base / "ledger.csv"
        with catalog.open("w", newline="") as f:
            f.write(ledger)
        shutil.copyfile(sender, receiver)
        report = json.loads(run([sys.executable, APP, "audit", catalog, delivery])[0])
        assert report["finding_counts"] == {"renamed": 1}
        print(json.dumps({"source_name": source.name, "source_sha256": sha,
                          "unaltered_sample_result": diagnostic.strip(),
                          "ffmpeg_pcm_sha256": digest, "field_sample_catalog": row,
                          "observed_media_info": {k:media[1][k] for k in ("SamplingRate","Channels","BitDepth")},
                          "receipt_on_accessioned_copy": report}, indent=2))


if __name__ == "__main__":
    validate(Path(sys.argv[1]))
