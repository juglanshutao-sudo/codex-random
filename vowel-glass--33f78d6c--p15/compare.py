"""Audition the same passage of two scores, preserving everything leading into it."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from vowel_glass import (FIELDS, RATE, excited_pitch, first_sample, interpolate,
                         output_bundle, parse_time, read_score, synthesize,
                         time_text, trace_marks, write_wave)

GAP = RATE * 3 // 10
EDGE = RATE // 200


def cut(score, first, stop):
    clip = synthesize(score)[first:stop].copy()
    edge = min(EDGE, len(clip) // 2)
    if edge:
        fade = .5 - .5 * np.cos(np.pi * np.arange(edge) / edge)
        clip[:edge] = np.rint(clip[:edge] * fade)
        clip[-edge:] = np.rint(clip[-edge:] * fade[::-1])
    return clip


def compare(a, b, start, end, destination):
    if not 0 <= start < end <= min(a.marks[-1], b.marks[-1]):
        raise ValueError("select an increasing time range contained in both scores")
    first, stop = first_sample(start), first_sample(end)
    size = stop-first
    if size < 2 * EDGE:
        raise ValueError("select at least 240 samples (10 ms) for an audition")
    with output_bundle(destination) as bundle:
        clip_a, clip_b = cut(a, first, stop), cut(b, first, stop)
        sound = np.concatenate((clip_a, np.zeros(GAP, dtype="<i2"), clip_b)).astype("<i2")
        write_wave(bundle / "audition.wav", sound)
        marks = trace_marks(start, end, a.marks + b.marks)
        times = np.array(marks, dtype=float)
        controls = []
        for score in (a, b):
            row = interpolate(score, times)
            controls.append(np.column_stack((row, excited_pitch(times, row))))
        with (bundle / "comparison.csv").open("w", newline="", encoding="utf-8") as trace:
            writer = csv.writer(trace)
            writer.writerow(["score_seconds", "a_frame", "b_frame"] +
                            [f"{take}_{field}" for take in ("a", "b") for field in (*FIELDS, "exciter_hz")])
            for mark, left, right in zip(marks, *controls):
                relative = first_sample(mark) - first
                writer.writerow([time_text(mark), relative, size+GAP+relative,
                                 *(f"{v:.8f}" for v in (*left, *right))])
        delta = (clip_b.astype(float) - clip_a.astype(float)) / 32768
        info = {"a_title": a.title, "b_title": b.title, "a_score": a.filename, "b_score": b.filename,
                "a_score_sha256": a.digest, "b_score_sha256": b.digest, "score_start": time_text(start),
                "score_end": time_text(end), "source_first_frame": first, "source_stop_frame": stop,
                "excerpt_frames": size, "b_start_frame": size + GAP, "gap_frames": GAP,
                "edge_fade_frames": EDGE, "rate_hz": RATE,
                "changed_samples": int(np.count_nonzero(delta)),
                "difference_rms": float(np.sqrt(np.mean(delta**2)))}
        (bundle/"cue.json").write_text(json.dumps(info, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("a", type=Path, help="first .vgs score")
    parser.add_argument("b", type=Path, help="second .vgs score")
    parser.add_argument("start", type=parse_time, help="inclusive score time, seconds")
    parser.add_argument("end", type=parse_time, help="exclusive score time, seconds")
    parser.add_argument("output", type=Path, help="new output directory")
    args = parser.parse_args()
    try:
        info = compare(read_score(args.a), read_score(args.b), args.start, args.end, args.output)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"vowel-glass: {exc}\n")
    print(f"A at 0 s, B at {info['b_start_frame']/RATE:.5f} s | {args.output}/audition.wav")


if __name__ == "__main__":
    main()
