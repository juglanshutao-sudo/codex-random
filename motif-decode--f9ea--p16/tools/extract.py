"""Rebuild the labeled CSV from the unmodified public Groove MIDI v1.0.0 ZIP."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile

from groove import ticks

ROOT = Path(__file__).resolve().parents[1]
VOICES = {"hat": [22, 42, 26, 46], "ride": [51, 53, 59], "snare": [37, 38, 40], "kick": [36]}


def extract(archive, destination):
    with ZipFile(archive) as z:
        info = csv.DictReader(io.StringIO(z.read("groove/info.csv").decode()))
        tracks = {row["id"]: row for row in info}
        with (ROOT / "data/annotations.csv").open() as fp, destination.open("w", newline="") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow(("id", "group", "split", "label", "source", "intervals_ms"))
            provenance = []
            for annotation in csv.DictReader(fp):
                group = annotation["recording"]
                track = tracks[group]
                name = track["midi_filename"]
                data = z.read("groove/" + name)
                ppq, tempo, hits = ticks(data)
                voice = annotation["voice"]
                onsets = sorted({t for t, p in hits if p in VOICES[voice]})
                index = int(annotation["first_event"])
                trace = onsets[index:index+7]
                if len(trace) != 7:
                    raise ValueError(f"incomplete clip: {group}")
                milliseconds = [(b-a)*tempo/(1000*ppq) for a, b in zip(trace, trace[1:])]
                provenance.append((group, name, hashlib.sha256(data).hexdigest(), ppq, tempo, " ".join(map(str, trace))))
                for scale, tag in [(1.0, "recorded"), (0.72, "scaled-fast"), (1.37, "scaled-slow")]:
                    writer.writerow((f"{group}/{tag}", group, annotation["split"], annotation["label"], tag,
                                     " ".join(f"{v*scale:.5f}" for v in milliseconds)))
    with destination.with_name("provenance.csv").open("w", newline="") as fp:
        writer = csv.writer(fp, lineterminator="\n")
        writer.writerow(("group","archive_member_after_groove","midi_sha256","ppq","quarter_us","onset_ticks"))
        writer.writerows(provenance)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--out", type=Path, default=ROOT / "data/samples.csv")
    args = p.parse_args()
    extract(args.archive, args.out)
