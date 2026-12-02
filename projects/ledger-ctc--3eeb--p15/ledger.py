"""Train a five-note frame classifier and examine CTC hypotheses from a WAV."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
import wave

import numpy as np

from ctc import collapse, forced_path, prefix_beam
from tones import FrameModel, HOP, LABELS, RATE, features, read_wave, synthesize, train, write_wave

FEATURE_ID = "hann320-hop160-rfft1024-pitchband11-v1"


def bounded(low, high):
    def convert(value):
        number = int(value)
        if not low <= number <= high:
            raise argparse.ArgumentTypeError(f"expected {low} to {high}")
        return number
    return convert


def write_text(path, body):
    """Atomic replacement keeps previous result intact if encoding or writing fails."""
    path = Path(path)
    with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", newline="", delete=False) as temp:
        name = temp.name
        try:
            temp.write(body)
            temp.flush()
            os.fsync(temp.fileno())
            temp.close()
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)


def pretty(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def save_model(path, model, seed, phrases):
    record = dict(format="ledger-frame-v1", labels=list(LABELS), rate=RATE, hop=HOP,
                  features=FEATURE_ID, training=dict(seed=seed, phrases=phrases),
                  means=model.means.tolist(), precision=model.precision.tolist(),
                  distance_limits=model.distance_limits.tolist())
    write_text(path, pretty(record))


def load_model(path):
    raw = Path(path).read_bytes()
    record = json.loads(raw)
    try:
        spec = (record["format"], tuple(record["labels"]), record["rate"], record["hop"], record["features"])
        if spec != ("ledger-frame-v1", LABELS, RATE, HOP, FEATURE_ID):
            raise ValueError("incompatible model schema, vocabulary or feature extraction")
        arrays = [np.asarray(record[k], dtype=float) for k in ("means", "precision", "distance_limits")]
        means, precision, limits = arrays
        if [a.shape for a in arrays] != [(6, 11), (11, 11), (6,)] or not all(np.isfinite(a).all() for a in arrays):
            raise ValueError("invalid model shapes or non-finite values")
        if not np.allclose(precision, precision.T) or (limits <= 0).any():
            raise ValueError("invalid distance model")
        np.linalg.cholesky(precision)
    except (TypeError, KeyError, np.linalg.LinAlgError) as error:
        raise ValueError("malformed frame model") from error
    return FrameModel(*arrays), hashlib.sha256(raw).hexdigest()


def spans(path, samples):
    starts = np.flatnonzero(np.r_[True, np.diff(path) != 0])
    return [dict(label=LABELS[int(path[a])], start_frame=int(a), end_frame=int(b),
                 start_s=round(a * HOP / RATE, 6), end_s=round(min(b * HOP, samples) / RATE, 6))
            for a,b in zip(starts, [*starts[1:], len(path)])]


def letters(indices):
    return "".join(LABELS[i] for i in indices)


def decode(model, signal, beam, top):
    if not 1 <= top <= beam:
        raise ValueError("--top must be positive and at most --beam")
    x = features(signal)
    matrix = model.posteriors(x)
    nearest = matrix.argmax(axis=1)
    dist = model.distances(x)[np.arange(len(x)), nearest]
    outside = dist > model.distance_limits[nearest]
    ranked = prefix_beam(matrix, beam)
    winner = ranked[0][0]
    path = forced_path(matrix, winner)
    reasons = []
    outside_share = float(outside.mean())
    if outside_share > .20:
        reasons.append("outside_training_region")
    if not winner:
        reasons.append("no_note_hypothesis")
    if len(ranked) > 1 and ranked[0][1] - ranked[1][1] < math.log(3):
        reasons.append("close_candidates")
    if any(s < 2 for c,s in ((r["label"],r["end_frame"]-r["start_frame"]) for r in spans(path, len(signal))) if c != "_"):
        reasons.append("one_frame_note")
    if beam == 1:
        reasons.append("no_competing_beam")
    status = "review" if reasons else "decoded"
    return dict(format="ledger-decode-v1", status=status, reasons=reasons,
                duration_s=len(signal)/RATE, hop_s=HOP/RATE, frames=len(matrix), labels=list(LABELS),
                beam_width=beam, retained_mass=min(1.,sum(math.exp(score) for _, score in ranked)),
                outside_frame_fraction=outside_share, greedy=letters(collapse(nearest)),
                candidates=[dict(notes=letters(key), retained_log_mass=score) for key, score in ranked[:top]],
                alignment=spans(path, len(signal))), matrix, path, outside


def main():
    parser = argparse.ArgumentParser(description="小字解码室 · 五音单旋律的 CTC 解码与逐帧核对")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("train", help="用合成帧标签训练并保存模型")
    p.add_argument("model", type=Path)
    p.add_argument("--seed", type=bounded(0, 2**32-1), default=18371)
    p.add_argument("--phrases", type=bounded(8, 1000), default=48)
    p = sub.add_parser("synth", help="按谱面生成示范录音和可选参考边界")
    p.add_argument("notes", help="C D E G A 中的音名，例 CCDAGE")
    p.add_argument("wav", type=Path)
    p.add_argument("--seed", type=bounded(0, 2**32-1), default=7643)
    p.add_argument("--truth", type=Path)
    p = sub.add_parser("decode", help="载入已保存模型，解码 8 kHz、16 位、单声道 WAV")
    p.add_argument("model", type=Path)
    p.add_argument("wav", type=Path)
    p.add_argument("--beam", type=bounded(1, 256), default=24)
    p.add_argument("--top", type=bounded(1, 256), default=3)
    p.add_argument("--json", type=Path)
    p.add_argument("--frames", type=Path, help="输出逐帧后验、贪心标签与第一候选的强制对齐")
    args = parser.parse_args()
    try:
        if args.cmd == "train":
            model = train(args.seed, args.phrases)
            save_model(args.model, model, args.seed, args.phrases)
            print(f"已保存 {args.model} · {args.phrases} 条训练乐句 · 种子 {args.seed}")
        elif args.cmd == "synth":
            notes = "".join(args.notes.upper().split())
            if len(notes) > 280:
                raise ValueError("score exceeds 280 notes")
            separate_paths([args.wav, args.truth])
            signal, truth = synthesize(notes, args.seed)
            write_wave(args.wav, signal)
            if args.truth:
                write_text(args.truth, pretty(dict(notes=notes, seed=args.seed, alignment=spans(truth, len(signal)))))
            print(f"已保存 {args.wav} · {len(signal)/RATE:.2f} 秒")
        else:
            separate_paths([args.model, args.wav, args.frames, args.json])
            model, digest = load_model(args.model)
            signal = read_wave(args.wav)
            report, matrix, path, outside = decode(model, signal, args.beam, args.top)
            report["model_sha256"] = digest
            if args.frames:
                import io
                output = io.StringIO(newline="")
                writer = csv.writer(output, lineterminator="\n")
                writer.writerow(["frame","start_s","end_s","greedy","aligned","outside", *LABELS])
                for t, row in enumerate(matrix):
                    writer.writerow([t, t*HOP/RATE, min((t+1)*HOP,len(signal))/RATE,
                                     LABELS[row.argmax()], LABELS[path[t]], int(outside[t]), *row])
                write_text(args.frames, output.getvalue())
            if args.json:
                write_text(args.json, pretty(report))
            else:
                sys.stdout.write(pretty(report))
    except (ValueError, OSError, EOFError, wave.Error) as error:
        parser.exit(2, f"错误：{error}\n")


def separate_paths(paths):
    identities = [Path(p).resolve() for p in paths if p is not None]
    if len(set(identities)) != len(identities):
        raise ValueError("input and output paths must be distinct")


if __name__ == "__main__":
    main()
