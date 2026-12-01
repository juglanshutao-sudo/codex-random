"""A/B a score edit at the same absolute steps. Sustains retain their original envelopes."""
from collections import Counter
import tempfile
import wave
from pathlib import Path

from render import frame, write_wav
from score import PPQ, compile_score, timing


def write_pair(a, b, output, first, count, solo, rate):
    if any(a[k] != b[k] for k in ("bpm", "division")):
        raise ValueError("paired auditions require the same bpm and division")
    if count < 1 or first < 0 or first + count > min(a["length"], b["length"]):
        raise ValueError("audition window must fit both scores")
    dest = Path(output)
    if dest.exists():
        raise ValueError(f"output already exists: {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tempo, unit = timing(a)
    lo, hi = first*unit, (first+count)*unit
    pause = frame(PPQ, rate, tempo)
    with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
        temp = Path(scratch)
        logs = []
        for letter, s in (("A", a), ("B", b)):
            names = [v["name"] for v in s["voices"]]
            if solo is not None and solo not in names:
                raise ValueError(f"{letter} has no voice {solo!r}")
            notes = [n for n in compile_score(s) if (solo is None or names[n.voice] == solo)
                     and n.start < hi and n.end > lo]
            logs.append(Counter((names[n.voice], n.start, n.end, n.pitch, n.velocity) for n in notes))
            write_wav(temp/f"{letter}.wav", s, notes, rate, (first, first+count))
        stage = temp/"bundle"
        stage.mkdir()
        with wave.open(str(stage/"audition-ab.wav"), "wb") as out:
            out.setparams((2, 2, rate, 0, "NONE", "PCM"))
            for letter in ("A", "B"):
                if letter == "B":
                    out.writeframesraw(bytes(pause*4))
                with wave.open(str(temp/f"{letter}.wav"), "rb") as part:
                    while block := part.readframes(8192):
                        out.writeframesraw(block)
        rows = [f"A: {a['title']}", f"B: {b['title']}", f"Window: steps [{first}, {first+count})",
                f"Voice: {solo or 'all'}", f"Inserted silence: {pause} frames at {rate} Hz",
                "Side\tVoice\tStart tick\tEnd tick\tPitch\tVelocity"]
        for side, diff in (("A only", logs[0]-logs[1]), ("B only", logs[1]-logs[0])):
            for row in sorted(diff.elements(), key=lambda x: (x[1],x[0])):
                rows.append("\t".join(map(str,(side,*row))))
        (stage/"changes.txt").write_text("\n".join(rows)+"\n", encoding="utf-8")
        stage.rename(dest)
