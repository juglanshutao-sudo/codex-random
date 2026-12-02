"""Train a five-note frame classifier and examine CTC hypotheses from a WAV."""
import argparse
import csv
from contextlib import ExitStack
import hashlib
import io
import json
import math
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import wave

import numpy as np

from ctc import collapse, forced_path, prefix_beam, sequence_log_mass
from tones import FrameModel, HOP, LABELS, RATE, features, read_wave, synthesize, train, write_wave

FEATURE_ID = "hann320-hop160-rfft1024-pitchband11-v1"


def bounded(low, high):
    def convert(value):
        number = int(value)
        if not low <= number <= high:
            raise argparse.ArgumentTypeError(f"expected {low} to {high}")
        return number
    return convert


def publish(outputs, *, force=False):
    """Publish fully staged files. Default creation cannot clobber an existing path."""
    staged = []
    published = []
    separate_paths([path for path, _ in outputs])
    with ExitStack() as temps:
        for destination, body in outputs:
            path = Path(destination)
            temp = Path(temps.enter_context(TemporaryDirectory(dir=path.parent)))
            fresh = temp / "new"
            old = None
            if path.is_symlink() or path.exists():
                if not force:
                    raise FileExistsError(f"output already exists: {path} (use --force to replace a file)")
                if path.is_symlink() or not path.is_file():
                    raise ValueError(f"output must be a regular file: {path}")
                old = temp / "old"
                shutil.copy2(path, old)
            with fresh.open("wb") as stream:
                stream.write(body)
                stream.flush()
                if old is not None:
                    # Apply only ordinary rwx bits before the replacement becomes visible.
                    fresh.chmod(old.stat().st_mode & 0o777)
                os.fsync(stream.fileno())
            staged.append((path, fresh, old))
        try:
            for path, fresh, old in staged:
                if old is None:
                    # Atomic create, including when another writer wins after staging.
                    os.link(fresh, path)
                else:
                    os.replace(fresh, path)
                published.append((path, old))
        except OSError:
            for path, old in reversed(published):
                if old is None:
                    path.unlink()
                else:
                    os.replace(old, path)
            raise


def pretty(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def save_model(path, model, seed, phrases, *, force=False):
    record = dict(format="ledger-frame-v1", labels=list(LABELS), rate=RATE, hop=HOP,
                  features=FEATURE_ID, training=dict(seed=seed, phrases=phrases),
                  means=model.means.tolist(), precision=model.precision.tolist(),
                  distance_limits=model.distance_limits.tolist())
    publish([(path, pretty(record).encode("utf-8"))], force=force)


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


def decode(model, signal, beam, top, check_notes=None):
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
    segments = spans(path, len(signal))
    report = dict(format="ledger-decode-v1", status=status, reasons=reasons,
                duration_s=len(signal)/RATE, hop_s=HOP/RATE, frames=len(matrix), labels=list(LABELS),
                beam_width=beam, retained_mass=min(1.,sum(math.exp(score) for _, score in ranked)),
                outside_frame_fraction=outside_share, greedy=letters(collapse(nearest)),
                candidates=[dict(notes=letters(key), retained_log_mass=score) for key, score in ranked[:top]],
                alignment=segments)
    for candidate, (key, _) in zip(report["candidates"], ranked):
        candidate["exact_log_mass"] = sequence_log_mass(matrix, key)
    if check_notes is not None:
        if any(c not in LABELS[1:] for c in check_notes):
            raise ValueError("checked notes must use only C D E G A")
        key = tuple(LABELS.index(c) for c in check_notes)
        total = sequence_log_mass(matrix, key)
        possible = math.isfinite(total)
        report["checked_score"] = dict(notes=check_notes, possible=possible,
            exact_log_mass=total if possible else None,
            alignment=spans(forced_path(matrix,key),len(signal)) if possible else [])
    return report, matrix, path, outside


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
    p.add_argument("--check-notes", help="另给待核对谱面，计算完整路径质量与约束对齐")
    p.add_argument("--json", type=Path)
    p.add_argument("--frames", type=Path, help="输出逐帧后验、贪心标签与第一候选的强制对齐")
    for command in sub.choices.values():
        command.add_argument("--force", action="store_true", help="允许替换已有普通输出文件")
    args = parser.parse_args()
    try:
        if args.cmd == "train":
            model = train(args.seed, args.phrases)
            save_model(args.model, model, args.seed, args.phrases, force=args.force)
            print(f"已保存 {args.model} · {args.phrases} 条训练乐句 · 种子 {args.seed}")
        elif args.cmd == "synth":
            notes = "".join(args.notes.upper().split())
            if len(notes) > 280:
                raise ValueError("score exceeds 280 notes")
            separate_paths([args.wav, args.truth])
            signal, truth = synthesize(notes, args.seed)
            audio = io.BytesIO()
            write_wave(audio, signal)
            outputs = [(args.wav, audio.getvalue())]
            if args.truth:
                reference = dict(notes=notes, seed=args.seed, alignment=spans(truth,len(signal)))
                outputs.append((args.truth, pretty(reference).encode("utf-8")))
            publish(outputs, force=args.force)
            print(f"已保存 {args.wav} · {len(signal)/RATE:.2f} 秒")
        else:
            separate_paths([args.model, args.wav, args.frames, args.json])
            model, digest = load_model(args.model)
            signal = read_wave(args.wav)
            checked = "".join(args.check_notes.upper().split()) if args.check_notes is not None else None
            report, matrix, path, outside = decode(model, signal, args.beam, args.top, checked)
            report["model_sha256"] = digest
            outputs = []
            if args.frames:
                output = io.StringIO(newline="")
                writer = csv.writer(output, lineterminator="\n")
                writer.writerow(["frame","start_s","end_s","greedy","aligned","outside", *LABELS])
                for t, row in enumerate(matrix):
                    writer.writerow([t, t*HOP/RATE, min((t+1)*HOP,len(signal))/RATE,
                                     LABELS[row.argmax()], LABELS[path[t]], int(outside[t]), *row])
                outputs.append((args.frames, output.getvalue().encode("utf-8")))
            if args.json:
                outputs.append((args.json, pretty(report).encode("utf-8")))
            publish(outputs, force=args.force)
            if not args.json:
                sys.stdout.write(pretty(report))
    except (ValueError, OSError, EOFError, wave.Error) as error:
        parser.exit(2, f"错误：{error}\n")


def separate_paths(paths):
    paths = [Path(p) for p in paths if p is not None]
    names = {p.resolve() for p in paths}
    files = [p.stat() for p in paths if p.exists()]
    inodes = {(stat.st_dev, stat.st_ino) for stat in files}
    if len(names) != len(paths) or len(inodes) != len(files):
        raise ValueError("input and output paths must be distinct")


if __name__ == "__main__":
    main()
