"""Corpus reader and duration-normalized pitch class evidence."""
import csv
import math
import hashlib
from pathlib import Path


def fingerprint(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def text_field(value):
    return isinstance(value, str) and bool(value.strip()) and value.isprintable()


def sounding_label(value):
    return text_field(value) and value != "N"


def corpus(path):
    seen = set()
    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file, delimiter="\t")
        if reader.fieldnames != ["piece", "chord_sequence"]:
            raise ValueError("TSV 表头需为 piece 与 chord_sequence")
        for row in reader:
            piece = row["piece"]
            if not piece or piece in seen or None in row:
                raise ValueError(f"无效或重复曲名 {piece!r}")
            seen.add(piece)
            frames = []
            for position, token in enumerate((row["chord_sequence"] or "").split(), 1):
                location = f"{piece} 第 {position} 格"
                if token.count("@") != 1:
                    raise ValueError(f"{location}：需要 标签@MIDI")
                chord, pitches = token.split("@")
                if chord != "N" and not sounding_label(chord):
                    raise ValueError(f"{location}：训练标签非法 {chord!r}")
                midi = [] if pitches == "-" else [int(n) for n in pitches.split(",")]
                if any(n < 0 or n > 127 for n in midi):
                    raise ValueError(f"{piece}: MIDI 仅支持 0..127")
                if (chord == "N") != (not midi):
                    raise ValueError(f"{piece}: N@- 用于静音")
                vector = [0] * 12
                for n in midi:
                    vector[n % 12] += 1
                frames.append((chord, vector))
            if not frames:
                raise ValueError(f"{piece}: 空乐句")
            yield piece, frames


def exposure(weights):
    # Each sounding segment supplies three effective pitch-class observations.
    total = sum(weights)
    return [3.0 * v / total for v in weights] if total else [0.0] * 12


def normalize(weights):
    total = sum(weights)
    return [v / total for v in weights]


def emissions(model, weights):
    x = exposure(weights)
    return [sum(w * math.log(p) for w, p in zip(x, row)) for row in model["emission"]]


def train(path):
    pieces = list(corpus(path))
    labels = sorted({y for _, frames in pieces for y, _ in frames if y != "N"})
    if not labels:
        raise ValueError("训练集需要发声的片段")
    k = len(labels)
    emit = [[0.5] * 12 for _ in labels]
    transitions = [[0.5] * k for _ in labels]
    initial = [0.5] * k
    counts = [0.5] * k
    for _, frames in pieces:
        previous = None
        for name, weights in frames:
            if name == "N":
                previous = None
                continue
            idx = labels.index(name)
            counts[idx] += 1
            if previous is None:
                initial[idx] += 1
            else:
                transitions[previous][idx] += 1
            for pc, value in enumerate(exposure(weights)):
                emit[idx][pc] += value
            previous = idx
    return {"format": "chord-model/1", "labels": labels, "emission": list(map(normalize, emit)),
            "transition": list(map(normalize, transitions)), "initial": normalize(initial),
            "frequency": normalize(counts), "smoothing": 0.5, "effective_notes": 3,
            "source_sha256": fingerprint(path), "training_pieces": [p for p, _ in pieces]}


def local(model, weights):
    if not any(weights):
        return "N"
    scores = [s + math.log(f) for s, f in zip(emissions(model, weights), model["frequency"])]
    return model["labels"][max(range(len(scores)), key=scores.__getitem__)]
