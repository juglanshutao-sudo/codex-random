"""Render a granular score to stereo PCM or verify a saved render recipe."""
import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import random
import shutil
import sys
from tempfile import mkdtemp
import wave


LEGACY_ENGINE = "grain-almanac/1"
ENGINE = "grain-almanac/2"
CHANNELS = ("auto", "mid", "side", "left", "right")
MAX_FRAMES = 6_000_000
MAX_TAPS = 24_000_000


def fields(data, keys, where):
    if not isinstance(data, dict) or set(data) != set(keys.split()):
        raise ValueError(f"{where} requires exactly these fields: {keys}")


def number(v, low, high, where):
    if type(v) not in (int, float) or not low <= v <= high:
        raise ValueError(f"{where} must be a number in [{low}, {high}]")
    return v


def pair(v, low, high, where):
    if not isinstance(v, list) or len(v) != 2:
        raise ValueError(f"{where} needs two endpoints")
    for a in v:
        number(a, low, high, where)


def inspect_score(score, sr):
    keys = "title sections"
    if isinstance(score, dict) and "source_channel" in score:
        keys += " source_channel"
    fields(score, keys, "score")
    if not isinstance(score["title"], str) or not score["title"].strip():
        raise ValueError("missing score title")
    sections = score["sections"]
    if not isinstance(sections, list) or not 1 <= len(sections) <= 64:
        raise ValueError("use 1..64 sections")
    frames = taps = 0
    for s in sections:
        fields(s, "name seconds density grain_ms scan scatter speed window pan spread gain fade_ms", "section")
        if not isinstance(s["name"], str) or not s["name"].strip():
            raise ValueError("missing section name")
        number(s["seconds"], 0.02, 120, "seconds")
        number(s["density"], 0.1, 200, "density")
        number(s["grain_ms"], 2, 500, "grain_ms")
        pair(s["scan"], 0, 1, "scan")
        number(s["scatter"], 0, 1, "scatter")
        number(s["speed"], -4, 4, "speed")
        if s["window"] not in ("hann", "sine", "triangle"):
            raise ValueError("window must be hann, sine or triangle")
        pair(s["pan"], -1, 1, "pan")
        number(s["spread"], 0, 2, "spread")
        number(s["gain"], 0, 1, "gain")
        pair(s["fade_ms"], 0, s["seconds"] * 1000, "fade_ms")
        frames += round(s["seconds"] * sr)
        taps += math.ceil(s["seconds"] * s["density"] + 1) * round(s["grain_ms"] * sr / 1000)
    if frames > MAX_FRAMES or taps > MAX_TAPS:
        raise ValueError("score exceeds 6 million output frames or 24 million grain samples")
    return frames


def pcm_values(wav, channels, width, frames):
    for start in range(0, frames, 8192):
        count = min(8192, frames - start)
        block = wav.readframes(count)
        if len(block) != count * channels * width:
            raise ValueError("truncated PCM data")
        if width == 1:
            yield from (v - 128 for v in block)
        else:
            yield from (int.from_bytes(block[i:i+width], "little", signed=True)
                        for i in range(0, len(block), width))


def read_source(path, mode="mid"):
    if mode not in CHANNELS:
        raise ValueError(f"source_channel must be one of {', '.join(CHANNELS)}")
    with path.open("rb") as raw:
        digest = hashlib.file_digest(raw, "sha256").hexdigest()
        raw.seek(0)
        with wave.open(raw) as wav:
            channels, width, sr, n, compression, _ = wav.getparams()
            if (channels not in (1, 2) or width not in (1, 2, 3, 4) or compression != "NONE"
                    or not 8000 <= sr <= 96000 or not 1 <= n <= MAX_FRAMES):
                raise ValueError("expected mono/stereo integer PCM, 8–96 kHz, 1..6000000 frames")
            scale = 2 ** (8 * width - 1)
            values = pcm_values(wav, channels, width, n)
            if channels == 1:
                if mode in ("right", "side"):
                    raise ValueError(f"source_channel {mode} requires a stereo source")
                return array("d", (x / scale for x in values)), sr, digest, "mono"
            selected = mode
            if mode == "auto":
                # Integer energy comparison is independent of PCM depth and rounding.
                left_energy = right_energy = sum_energy = 0
                for left, right in zip(values, values):
                    left_energy += left * left
                    right_energy += right * right
                    sum_energy += (left + right) ** 2
                strongest = max(left_energy, right_energy)
                selected = "mid"
                if 4 * sum_energy < strongest:
                    selected = "left" if left_energy >= right_energy else "right"
                wav.rewind()
                values = pcm_values(wav, channels, width, n)
            pairs = zip(values, values)
            if selected == "mid":
                data = ((a + b) / (2 * scale) for a, b in pairs)
            elif selected == "side":
                data = ((a - b) / (2 * scale) for a, b in pairs)
            elif selected == "left":
                data = (a / scale for a, _ in pairs)
            else:
                data = (b / scale for _, b in pairs)
            return array("d", data), sr, digest, selected


def read_at(signal, position):
    # Reflect inclusive endpoints. No jump directly from last sample to first.
    end = len(signal) - 1
    if not end:
        return signal[0]
    x = end - abs(position % (2 * end) - end)
    i = int(x)
    return signal[i] + (signal[min(end, i + 1)] - signal[i]) * (x - i)


def kernel(name, length):
    points = [i / (length - 1) for i in range(length)]
    if name == "triangle":
        values = [1 - abs(2 * t - 1) for t in points]
    elif name == "sine":
        values = [math.sin(math.pi * t) for t in points]
    else:
        values = [math.sin(math.pi * t) ** 2 for t in points]
    values[0] = values[-1] = 0.0
    return values


def lerp(pair_value, fraction):
    return pair_value[0] + (pair_value[1] - pair_value[0]) * fraction


def render_audio(path, source, sr, score, seed):
    total = inspect_score(score, sr)
    rng = random.Random(seed)
    summary = []
    with wave.open(str(path), "wb") as wav:
        wav.setparams((2, 2, sr, total, "NONE", "not compressed"))
        for s in score["sections"]:
            n = round(s["seconds"] * sr)
            left, right, weights = (array("d", [0]) * n for _ in range(3))
            length = max(3, round(s["grain_ms"] * sr / 1000))
            shape = kernel(s["window"], length)
            count = 0
            for event in range(math.ceil(s["seconds"] * s["density"]) + 1):
                start = round(event * sr / s["density"])
                if start >= n:
                    break
                phase = start / max(1, n - 1)
                center = lerp(s["scan"], phase) + rng.uniform(-s["scatter"], s["scatter"])
                source_start = center * (len(source) - 1) - (length - 1) / 2 * s["speed"]
                pan = lerp(s["pan"], phase) + rng.uniform(-s["spread"], s["spread"])
                angle = (min(1, max(-1, pan)) + 1) * math.pi / 4
                l, r = math.cos(angle), math.sin(angle)
                for i in range(min(length, n - start)):
                    v = read_at(source, source_start + i * s["speed"]) * shape[i]
                    left[start+i] += v * l
                    right[start+i] += v * r
                    weights[start+i] += shape[i]
                count += 1
            attack, release = (round(ms * sr / 1000) for ms in s["fade_ms"])
            pcm = array("h")
            peak = 0
            energy = [0, 0]
            for i in range(n):
                envelope = min(1, i / max(1, attack), (n - i - 1) / max(1, release))
                gain = s["gain"] * envelope / max(1, weights[i])
                a, b = round(32767 * gain * left[i]), round(32767 * gain * right[i])
                pcm.extend((a, b))
                peak = max(peak, abs(a), abs(b))
                energy[0] += a*a
                energy[1] += b*b
            if sys.byteorder != "little":
                pcm.byteswap()
            wav.writeframesraw(pcm.tobytes())
            summary.append(dict(name=s["name"], frames=n, grains=count, peak_pcm=peak,
                                rms_pcm=[round(math.sqrt(e/n), 3) for e in energy]))
    return summary


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_recipe(saved, rendered, path="recipe"):
    if type(saved) is not type(rendered):
        raise ValueError(f"{path} differs from rendered recipe")
    if isinstance(rendered, dict):
        for key in sorted(saved.keys() ^ rendered.keys()):
            raise ValueError(f"{path}.{key} differs from rendered recipe (missing or unexpected field)")
        for key, value in rendered.items():
            verify_recipe(saved[key], value, f"{path}.{key}")
    elif isinstance(rendered, list):
        if len(saved) != len(rendered):
            raise ValueError(f"{path} length differs from rendered recipe")
        for i, (a, b) in enumerate(zip(saved, rendered)):
            verify_recipe(a, b, f"{path}[{i}]")
    elif saved != rendered:
        raise ValueError(f"{path} differs from rendered recipe")


def make_bundle(source_path, score, seed, out, expected=None):
    if out.exists():
        raise ValueError(f"choose a new output directory: {out}")
    if not isinstance(score, dict):
        raise ValueError("expected a JSON score object")
    engine = expected.get("engine") if expected is not None else ENGINE
    if engine not in (ENGINE, LEGACY_ENGINE):
        raise ValueError("unknown render engine in recipe")
    if engine == LEGACY_ENGINE and "source_channel" in score:
        raise ValueError("source_channel is unavailable in version 1 recipes")
    mode = "mid" if engine == LEGACY_ENGINE else score.get("source_channel", "auto")
    source, sr, source_digest, selected = read_source(source_path, mode)
    if expected is not None and expected.get("source_sha256") != source_digest:
        raise ValueError("source SHA-256 differs from recipe")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(mkdtemp(prefix=".grain-", dir=out.parent))
    try:
        path = tmp / "mix.wav"
        summary = render_audio(path, source, sr, score, seed)
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        recipe = dict(engine=engine, source_sha256=source_digest, seed=seed, score=score,
                      sample_rate=sr, sections=summary, wav_sha256=digest)
        if engine == ENGINE:
            recipe["channel_used"] = selected
        if expected is not None:
            verify_recipe(expected, recipe)
        (tmp / "recipe.json").write_text(json.dumps(recipe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.rename(out)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return recipe


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    draw = sub.add_parser("render", help="compose from an editable JSON score")
    draw.add_argument("source", type=Path)
    draw.add_argument("score", type=Path)
    draw.add_argument("out", type=Path)
    draw.add_argument("--seed", type=int, default=37)
    replay = sub.add_parser("replay", help="verify the source and rendered WAV against a recipe")
    replay.add_argument("source", type=Path)
    replay.add_argument("recipe", type=Path)
    replay.add_argument("out", type=Path)
    a = p.parse_args()
    try:
        if a.command == "render":
            result = make_bundle(a.source, load_json(a.score), a.seed, a.out)
        else:
            saved = load_json(a.recipe)
            if not isinstance(saved, dict) or saved.get("engine") not in (ENGINE, LEGACY_ENGINE):
                raise ValueError(f"expected recipe for {ENGINE}")
            result = make_bundle(a.source, saved["score"], saved["seed"], a.out, saved)
        print(f'{a.out}/mix.wav  {sum(s["grains"] for s in result["sections"])} grains  SHA-256 {result["wav_sha256"]}')
    except (ValueError, OSError, EOFError, wave.Error, KeyError) as exc:
        p.exit(2, f"grain: {exc}\n")


if __name__ == "__main__":
    main()
