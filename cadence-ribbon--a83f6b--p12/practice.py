"""Make time-aligned listening editions of one verified Cadence Ribbon take."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import tempfile
import wave

import numpy as np

from cadence import quantize, soundfield
from clockwork import frame_at, RATE
from verify import require, verify


def read_notes(file):
    with file.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    for r in rows:
        for field in ("beat", "frame", "midi"):
            r[field] = int(r[field])
        for field in ("gain", "pan", "brightness", "duration_s"):
            r[field] = float(r[field])
    return rows


def export(take, receipt, out):
    require(not out.exists(), f"output exists: {out} (choose a new directory)")
    verified = verify(take, receipt)
    score = json.loads((take / "score.json").read_text())
    rows = read_notes(take / "beats.csv")
    uniform = []
    cues = []
    for r in rows:
        # Keep every performance parameter; only the local attack clock changes.
        fixed = frame_at(r["beat"], score["beats"], 0, score["clock_seconds"])
        uniform.append(dict(r, frame=fixed))
        cues.append(dict(part=r["part"], beat=r["beat"], midi=r["midi"], phase_frame=r["frame"],
                         straight_frame=fixed, difference_ms=round(1000*(r["frame"]-fixed)/RATE, 4)))
    uniform.sort(key=lambda row: row["frame"])
    versions = {"phase.wav": rows, "straight.wav": uniform}
    for part in score["parts"]:
        name = part["name"]
        require(isinstance(name, str) and re.fullmatch(r"[a-z][a-z0-9-]{0,31}", name),
                "unsupported part name")
        versions[f"stems/{name}.wav"] = [r for r in rows if r["part"] == name]

    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".cadence-practice-", dir=out.parent) as temp:
        scratch = Path(temp)
        edition = scratch / "edition"
        (edition / "stems").mkdir(parents=True)
        # Keep one floating-point field at a time. All mixes and stems share one
        # gain so the only deliberate change in the two ensemble files is timing.
        gain = score["master_gain"]
        fields = {}
        for index, (name, notes) in enumerate(versions.items()):
            field = soundfield(notes, score["frames"])
            if name == "phase.wav":
                rebuilt = quantize(field, score["master_gain"])
                require(hashlib.sha256(rebuilt.tobytes()).hexdigest() == score["pcm_sha256"],
                        "beat ledger synthesis disagrees with original PCM (check NumPy/version)")
                del rebuilt
            gain = min(gain, float(.84 / np.max(np.abs(field))))
            fields[name] = scratch / f"field-{index}.npy"
            np.save(fields[name], field)
            del field
        for name, path in fields.items():
            pcm = quantize(np.load(path, mmap_mode="r"), gain)
            with wave.open(str(edition / name), "wb") as w:
                w.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
                w.writeframes(pcm.tobytes())
            path.unlink()
        with (edition / "cues.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=cues[0].keys())
            writer.writeheader()
            writer.writerows(cues)
        summary = dict(movement=score["movement"], seed=score["seed"], sample_rate=RATE,
                       frames=score["frames"], reunion_frame=verified["reunion_frame"], common_gain=gain,
                       files=list(versions), input_sha256=verified["sha256"])
        (edition / "edition.json").write_text(json.dumps(summary, indent=2) + "\n")
        edition.rename(out)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("take", type=Path, help="take with audio.wav, beats.csv, score.json and receipt.json")
    parser.add_argument("--receipt", type=Path, help="check the source against a retained receipt")
    parser.add_argument("--out", type=Path, required=True, help="new directory for WAVs, cues and edition metadata")
    args = parser.parse_args()
    try:
        info = export(args.take, args.receipt or args.take / "receipt.json", args.out)
    except (OSError, ValueError, KeyError, TypeError, EOFError, csv.Error, wave.Error) as exc:
        parser.exit(1, f"practice export failed: {exc}\n")
    print(f'{info["movement"]} · 2 ensemble editions + 3 stems · landing frame {info["reunion_frame"]}\n{args.out}')


if __name__ == "__main__":
    main()
