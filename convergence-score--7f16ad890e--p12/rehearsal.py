"""Aligned rehearsal stems and before / on / after comparisons for convergence points."""
import csv
import math

import numpy as np

from audition import RATE, frame_count, synthesize, write_pcm


def bounds(perf, anchor, before, after):
    total = frame_count(perf)
    if anchor is None:
        if before is not None or after is not None:
            raise ValueError("--before and --after require --anchor")
        return 0, total
    if not 1 <= anchor <= len(perf.markers):
        raise ValueError(f"--anchor must be between 1 and {len(perf.markers)}")
    before = 1.25 if before is None else before
    after = 1.5 if after is None else after
    if not all(math.isfinite(x) and 0.001 <= x <= 120 for x in (before, after)):
        raise ValueError("--before and --after must be finite, between 0.001 and 120 seconds")
    center = round(perf.markers[anchor - 1][1] * perf.tick_seconds * RATE)
    return max(0, center - round(before * RATE)), min(total, center + round(after * RATE))


def neighbours(path, score, perf, chosen, first, stop):
    """Compare attacks of the same theme note across voices using decoded MIDI ticks."""
    notes = {v.channel: sorted((n for n in perf.notes if n.channel == v.channel), key=lambda n: n.start)
             for v in score.voices}
    beats = [event.note.beat for event in score.voices[0].events]
    meetings = []
    with path.open("w", encoding="utf8", newline="") as file:
        w = csv.writer(file, delimiter="\t", lineterminator="\n")
        w.writerow(["anchor", "label", "position", "theme_beat", "voice", "pitch", "on_tick",
                    "absolute_s", "from_anchor_ms", "same_beat_spread_ms", "attack_inside_audio"])
        for i, (label, beat, _) in enumerate(score.anchors, start=1):
            if chosen is not None and i != chosen:
                continue
            center_tick = perf.markers[i - 1][1]
            center_frame = round(center_tick * perf.tick_seconds * RATE)
            meetings.append(dict(anchor=i, label=label, theme_beat=beat, midi_tick=center_tick,
                                 clip_frame=center_frame - first))
            index = beats.index(beat)
            for idx, role in [(index - 1, "before"), (index, "meeting"), (index + 1, "after")]:
                if not 0 <= idx < len(beats):
                    continue
                arrivals = [notes[v.channel][idx].start for v in score.voices]
                spread_ms = (max(arrivals) - min(arrivals)) * perf.tick_seconds * 1000
                for v in score.voices:
                    n = notes[v.channel][idx]
                    sec = n.start * perf.tick_seconds
                    frame = round(sec * RATE)
                    w.writerow([i, label, role, beats[idx], v.id, n.pitch, n.start, f"{sec:.9f}",
                                f"{(n.start-center_tick) * perf.tick_seconds * 1000:.6f}",
                                f"{spread_ms:.6f}", int(first <= frame < stop)])
    return meetings


def write_rehearsal(stage, score, perf, anchor, before, after):
    first, stop = bounds(perf, anchor, before, after)
    mix = synthesize(perf, first, stop)
    peak = float(np.abs(mix).max())
    # An individual stem can exceed a destructively interfering mix. Find one safe
    # gain for the entire set. Process one stem at a time for long takes.
    for v in score.voices:
        stem = synthesize(perf, first, stop, v.channel)
        peak = max(peak, float(np.abs(stem).max()))
    gain = 0.87 * 32767 / peak if peak else 1.0
    write_pcm(stage / "ensemble.wav", mix, gain)
    del mix, stem
    parts = []
    for v in score.voices:
        name = f"part-{v.channel + 1:02d}-{v.id}.wav"
        write_pcm(stage / name, synthesize(perf, first, stop, v.channel), gain)
        parts.append(dict(voice=v.id, channel=v.channel + 1, file=name))
    meetings = neighbours(stage / "approach.tsv", score, perf, anchor, first, stop)
    return dict(title=score.title, sample_rate=RATE, first_frame=first, stop_frame_exclusive=stop,
                frames=stop-first, meetings=meetings, ensemble="ensemble.wav", parts=parts,
                approach="approach.tsv")
