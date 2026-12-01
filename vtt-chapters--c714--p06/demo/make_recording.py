"""Regenerate the original narrated fixture (requires FFmpeg with the flite filter)."""
import json
import subprocess
import tempfile
import wave
from fractions import Fraction
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SECTIONS = [
    ("The sounding line", "We lowered the bell into the well."),
    ("A second voice", "At the first chalk mark, a second voice answered. At the third, both voices stopped."),
    ("At the rim", "Back at the rim, the rope was warm."),
]
RATE = 16000

def main():
    with tempfile.TemporaryDirectory() as temp:
        pcm = []
        for idx, (_, text) in enumerate(SECTIONS):
            textfile = Path(temp) / "words.txt"
            textfile.write_text(text, encoding="utf-8")
            target = Path(temp) / f"{idx}.wav"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                            "flite=textfile=words.txt:voice=kal", "-ar", str(RATE),
                            "-c:a", "pcm_s16le", str(target)], cwd=temp, check=True)
            with wave.open(str(target)) as audio:
                pcm.append(audio.readframes(audio.getnframes()))
    lengths = [len(section) // 2 for section in pcm]
    ends = [0, lengths[0] + lengths[1] // 4, lengths[0] + 3 * lengths[1] // 4,
            lengths[0] + lengths[1], sum(lengths)]
    recordings = ROOT / "recordings"
    recordings.mkdir(exist_ok=True)
    names = []
    data = b"".join(pcm)
    for i, (start, end) in enumerate(zip(ends, ends[1:]), 1):
        path = recordings / f"reel-{i}.wav"
        with wave.open(str(path), "wb") as output:
            output.setparams((1, 2, RATE, 0, "NONE", ""))
            output.writeframes(data[2 * start : 2 * end])
        names.append(path.relative_to(ROOT).as_posix())
    anchors = [str(Fraction(sum(lengths[:i]), RATE)) for i in range(len(pcm))]
    book = {"title": "The Sounding Line", "tracks": names,
            "chapters": [{"start": t, "title": name} for t, (name, _) in zip(anchors, SECTIONS)]}
    (ROOT / "book.json").write_text(json.dumps(book, indent=2) + "\n", encoding="utf-8")

    label_times = [format(Decimal(sum(lengths[:i])) / RATE, "f") for i in range(len(pcm))]
    labels = []
    for i, (name, _) in enumerate(SECTIONS):
        end = label_times[min(i + 1, len(SECTIONS) - 1)]
        labels.append(f"{label_times[i]}\t{end}\t{name}\n")
    (ROOT / "labels.txt").write_text("".join(labels), encoding="utf-8")
    book.pop("chapters")
    book["labels"] = "labels.txt"
    (ROOT / "book-labels.json").write_text(json.dumps(book, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
