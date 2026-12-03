"""Offline composer for polytempo canons. Run python canon.py --help."""
import argparse
import csv
from contextlib import contextmanager
import hashlib
import io
import json
from pathlib import Path
import tempfile
import wave

from audition import RATE, TAIL, write_wav
from composition import Score
from smf import decode, encode
from rehearsal import write_rehearsal


def read_score(path):
    if path.stat().st_size > 2_000_000:
        raise ValueError("score exceeds 2 MB")
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key {key!r}")
            obj[key] = value
        return obj
    data = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique)
    return data, Score(data)


def json_text(data):
    return json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def format_beat(beat):
    """Keep compact legacy spelling wherever it preserves the full scored value."""
    compact = format(beat, "g")
    return compact if float(compact) == beat else repr(beat)


def artifacts(score, perf):
    """Compare decoded channel/pitch/tick data to the continuous score."""
    if perf.track_count != len(score.voices) + 1:
        raise ValueError("MIDI track count disagrees with score")
    if len(perf.markers) != len(score.anchors):
        raise ValueError("MIDI marker count disagrees with score")
    for (actual, tick), (expected, _, sec) in zip(perf.markers, score.anchors):
        if actual != expected or abs(tick * perf.tick_seconds - sec) > perf.tick_seconds / 2 + 1e-10:
            raise ValueError("MIDI marker times or labels disagree with score")
    if abs(perf.last_tick * perf.tick_seconds - score.end_second) > perf.tick_seconds / 2 + 1e-10:
        raise ValueError("MIDI ending disagrees with score")
    buf = io.StringIO(newline="")
    w = csv.writer(buf, delimiter="\t", lineterminator="\n")
    w.writerow("voice beat release_beat note midi_pitch velocity quarter_bpm target_on_s midi_on_s midi_off_s on_tick off_tick marker".split())
    measured = {beat: {} for _, beat, _ in score.anchors}
    labels = {beat: label for label, beat, _ in score.anchors}
    max_error = 0
    for v in score.voices:
        if (perf.controls.get((v.channel, "program")), perf.controls.get((v.channel, "pan"))) != (v.program, v.pan):
            raise ValueError(f"{v.id}: MIDI instrument or pan disagrees with score")
        played = sorted((p for p in perf.notes if p.channel == v.channel), key=lambda n: n.start)
        if len(played) != len(v.events):
            raise ValueError(f"{v.id}: MIDI note count disagrees with score")
        for e, p in zip(v.events, played):
            on, off = p.start * perf.tick_seconds, p.end * perf.tick_seconds
            err = max(abs(e.on - on), abs(e.off - off))
            max_error = max(max_error, err)
            if (p.pitch, p.velocity) != (e.note.pitch, e.note.velocity) or err > perf.tick_seconds / 2 + 1e-10:
                raise ValueError(f"{v.id}: MIDI note at beat {e.note.beat} disagrees with score")
            if e.note.beat in measured:
                measured[e.note.beat][v.id] = p.start
            pitch_name = "C C# D D# E F F# G G# A A# B".split()[p.pitch % 12] + str(p.pitch // 12 - 1)
            w.writerow([v.id, format_beat(e.note.beat), format_beat(e.note.release), pitch_name, p.pitch, p.velocity,
                        f"{e.bpm:.3f}", f"{e.on:.7f}", f"{on:.7f}", f"{off:.7f}", p.start, p.end,
                        labels.get(e.note.beat, "")])
    if len(perf.notes) != sum(len(v.events) for v in score.voices):
        raise ValueError("unexpected MIDI channels or notes")
    anchors = []
    for label, beat, sec in score.anchors:
        ticks = measured[beat]
        spread = (max(ticks.values()) - min(ticks.values())) * perf.tick_seconds
        anchors.append(dict(label=label, beat=beat, requested_second=sec, decoded_on_ticks=ticks,
                            actual_second=round(min(ticks.values()) * perf.tick_seconds, 8),
                            spread_ms=round(spread * 1000, 6)))
    return buf.getvalue(), dict(title=score.title, note_ons=len(perf.notes), tracks=perf.track_count,
                                tick_ms=round(perf.tick_seconds * 1000, 9),
                                worst_on_or_off_error_ms=round(max_error * 1000, 8), anchors=anchors)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def report(directory, score, perf):
    tsv, result = artifacts(score, perf)
    if (directory / "events.tsv").read_bytes() != tsv.encode():
        raise ValueError("events.tsv disagrees with decoded MIDI")
    with wave.open(str(directory / "audition.wav"), "rb") as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (2, 2, RATE):
            raise ValueError("audition WAV format mismatch")
        if w.getnframes() != round((perf.last_tick * perf.tick_seconds + TAIL) * RATE):
            raise ValueError("audition WAV duration mismatch")
        result["stereo_pcm_frames"] = w.getnframes()
    result["sha256"] = {f: digest(directory / f) for f in ("score.json", "performance.mid", "events.tsv", "audition.wav")}
    return result


@contextmanager
def new_directory(out):
    if out.exists() or out.is_symlink():
        raise ValueError("output already exists; choose a new take directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".canon-") as tmp:
        stage = Path(tmp) / "take"
        stage.mkdir()
        yield stage
        stage.rename(out)


def render(src, out):
    data, score = read_score(src)
    with new_directory(out) as stage:
        (stage / "score.json").write_text(json_text(data), encoding="utf8")
        midi = stage / "performance.mid"
        midi.write_bytes(encode(score))
        perf = decode(midi.read_bytes())
        tsv, _ = artifacts(score, perf)
        (stage / "events.tsv").write_bytes(tsv.encode())
        write_wav(stage / "audition.wav", perf)
        result = report(stage, score, perf)
        (stage / "check.json").write_text(json_text(result), encoding="utf8")
    return result


def open_verified(directory):
    _, score = read_score(directory / "score.json")
    perf = decode((directory / "performance.mid").read_bytes())
    result = report(directory, score, perf)
    if result != json.loads((directory / "check.json").read_text(encoding="utf8")):
        raise ValueError("take differs from its saved check.json")
    return score, perf, result


def verify(directory):
    return open_verified(directory)[2]


def rehearse(args):
    score, perf, proof = open_verified(args.take)
    with new_directory(args.out) as stage:
        result = write_rehearsal(stage, score, perf, args.anchor, args.before, args.after)
        result["source_midi_sha256"] = proof["sha256"]["performance.mid"]
        result["sha256"] = {p.name: digest(p) for p in sorted(stage.iterdir())}
        (stage / "rehearsal.json").write_text(json_text(result), encoding="utf8")
    return result


def main():
    parser = argparse.ArgumentParser(description="Score and audition a converging polytempo canon.")
    sub = parser.add_subparsers(dest="action", required=True)
    r = sub.add_parser("render", help="render a score into a new take directory")
    r.add_argument("score", type=Path)
    r.add_argument("out", type=Path)
    v = sub.add_parser("verify", help="reopen a take and compare its MIDI timing and saved files")
    v.add_argument("take", type=Path)
    h = sub.add_parser("rehearse", help="export aligned solo and ensemble WAVs from a verified take")
    h.add_argument("take", type=Path)
    h.add_argument("out", type=Path, help="new rehearsal directory")
    h.add_argument("--anchor", type=int, help="one-based anchor number; omit for the full piece")
    h.add_argument("--before", type=float, help="seconds before selected anchor (default 1.25)")
    h.add_argument("--after", type=float, help="seconds after selected anchor (default 1.5)")
    args = parser.parse_args()
    try:
        if args.action == "render":
            result = render(args.score, args.out)
        elif args.action == "rehearse":
            result = rehearse(args)
        else:
            result = verify(args.take)
    except (ValueError, OSError, EOFError, wave.Error, RecursionError) as e:
        parser.exit(2, f"canon: {e}\n")
    print(json_text(result), end="")


if __name__ == "__main__":
    main()
