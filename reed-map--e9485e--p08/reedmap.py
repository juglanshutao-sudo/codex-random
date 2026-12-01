"""Build portable, one-shot SFZ instruments from an editable key/velocity map."""
import argparse
import array
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import wave


class MapError(ValueError):
    pass


def integer(value, lo, hi, label):
    if type(value) is not int or not lo <= value <= hi:
        raise MapError(f"{label} must be an integer in {lo}..{hi}")
    return value


def interval(value, lo, hi, label):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise MapError(f"{label} needs two inclusive endpoints")
    start, end = (integer(n, lo, hi, label) for n in value)
    if start > end:
        raise MapError(f"{label} endpoints are reversed")
    return start, end


def validate(m):
    if not isinstance(m, dict) or type(m.get("version")) is not int or m["version"] != 1:
        raise MapError("expected a Reed Map version 1 document")
    if not isinstance(m.get("name"), str) or not m["name"].strip():
        raise MapError("name must contain text")
    low, high = interval(m.get("keys"), 0, 127, "instrument keys")
    if not isinstance(m.get("regions"), list):
        raise MapError("regions must be a list")
    ids = set()
    for r in m["regions"]:
        if not isinstance(r, dict):
            raise MapError("each region must be an object")
        rid = r.get("id")
        if not isinstance(rid, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", rid):
            raise MapError("region id must use ASCII letters, digits, dot, dash or underscore")
        if rid in ids:
            raise MapError(f"duplicate region id {rid}")
        ids.add(rid)
        interval(r.get("keys"), low, high, rid + " keys")
        interval(r.get("velocities"), 1, 127, rid + " velocities")
        integer(r.get("root"), 0, 127, rid + " root")
        sample = r.get("sample")
        if not isinstance(sample, str) or not sample.strip() or Path(sample).is_absolute():
            raise MapError(f"{rid}: expected sample path relative to map")
    return m


def read_map(path):
    return validate(json.loads(path.read_text(encoding="utf-8")))


def path_for(path, r):
    return (path.parent / r["sample"]).resolve()


def wave_data(path, keep=False):
    """Read in chunks even for validation; catch an overstated/truncated data chunk."""
    parts = []
    try:
        with wave.open(str(path), "rb") as f:
            c, w, rate, frames = f.getnchannels(), f.getsampwidth(), f.getframerate(), f.getnframes()
            if c not in (1, 2) or w not in (1, 2, 3, 4) or rate < 1 or frames < 1:
                raise MapError("requires nonempty mono/stereo 8/16/24/32-bit integer PCM")
            left = frames
            while left:
                count = min(left, 32768)
                data = f.readframes(count)
                if len(data) != count * c * w:
                    raise MapError("truncated PCM frames")
                if keep:
                    parts.append(data)
                left -= count
            # getnframes() floors the data chunk length, excluding a partial frame.
            # readframes reads the remaining chunk bytes, excluding the RIFF pad.
            if f.readframes(1):
                raise MapError("PCM data ends with a partial frame")
    except (OSError, EOFError, wave.Error, MapError) as e:
        raise MapError(f"{path}: {e or 'invalid WAV header'}") from e
    return c, w, rate, frames, b"".join(parts)


def save_map(path, m, *, create=False):
    validate(m)
    data = (json.dumps(m, ensure_ascii=False, indent=2) + "\n").encode()
    if create:
        with path.open("xb") as f:
            f.write(data)
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
    try:
        temp.write_bytes(data)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def cells(m):
    """Partition at every inclusive boundary. Merge equal adjacent key strips."""
    regions = m["regions"]
    cuts = sorted({m["keys"][0], m["keys"][1]+1,
                   *(n for r in regions for n in (r["keys"][0], r["keys"][1]+1))})
    prev = None
    for x, right in zip(cuts, cuts[1:]):
        active = [r for r in regions if r["keys"][0] <= x <= r["keys"][1]]
        steps = sorted({1, 128, *(n for r in active for n in (r["velocities"][0], r["velocities"][1]+1))})
        runs = []
        for y, top in zip(steps, steps[1:]):
            matches = tuple(sorted(r["id"] for r in active if r["velocities"][0] <= y <= r["velocities"][1]))
            if runs and runs[-1][2] == matches:
                runs[-1] = runs[-1][0], top-1, matches
            else:
                runs.append((y, top-1, matches))
        if prev and prev[2] == runs:
            prev = prev[0], right-1, runs
        else:
            if prev:
                yield from ((prev[0], prev[1], *run) for run in prev[2])
            prev = x, right-1, runs
    if prev:
        yield from ((prev[0], prev[1], *run) for run in prev[2])


def audit(path, m):
    counts = dict(unique=0, gap=0, overlap=0)
    defects = []
    for x, xx, y, yy, ids in cells(m):
        state = "unique" if len(ids) == 1 else "overlap" if ids else "gap"
        counts[state] += (xx-x+1) * (yy-y+1)
        if state != "unique":
            defects.append(dict(kind=state, keys=[x, xx], velocities=[y, yy], regions=ids))
    failures = []
    for p in sorted({path_for(path, r) for r in m["regions"]}):
        try:
            wave_data(p)
        except MapError as e:
            failures.append(str(e))
    return dict(valid=not defects and not failures, counts=counts, defects=defects, sample_errors=failures)


def select(path, m, key, velocity):
    integer(key, m["keys"][0], m["keys"][1], "playable key")
    integer(velocity, 1, 127, "note-on velocity")
    hits = [r for r in m["regions"] if r["keys"][0] <= key <= r["keys"][1]
            and r["velocities"][0] <= velocity <= r["velocities"][1]]
    if len(hits) != 1:
        ids = ", ".join(r["id"] for r in hits) or "(none)"
        raise MapError(f"key={key} velocity={velocity} selects {len(hits)} regions: {ids}")
    r = hits[0]
    return r, path_for(path, r), 2 ** ((key-r["root"])/12)


def render(source, dest, step, seconds):
    channels, width, rate, frames, pcm = wave_data(source, keep=True)
    # The caller sets a maximum duration, finite even at the lowest MIDI pitch.
    length = min(math.ceil(frames/step), round(seconds*rate))
    if length < 1:
        raise MapError("selected duration is shorter than one frame")
    def sample(index):
        offset = index * width
        if width == 1:
            return (pcm[offset]-128)*256
        return int.from_bytes(pcm[offset:offset+width], "little", signed=True) * 2**(16-width*8)
    samples = array.array("h")
    for i in range(length):
        pos = i*step
        a = min(frames-1, int(pos))
        b = min(frames-1, a+1)
        frac = pos-a
        for channel in range(channels):
            s = sample(a*channels+channel)
            value = s + (sample(b*channels+channel)-s)*frac
            samples.append(max(-32768, min(32767, round(value))))
    if sys.byteorder != "little":
        samples.byteswap()
    with dest.open("xb") as handle:
        with wave.open(handle, "wb") as f:
            f.setparams((channels, 2, rate, length, "NONE", "not compressed"))
            f.writeframes(samples.tobytes())
    return length, rate


def export(path, m, dest):
    if dest.exists() or dest.is_symlink():
        raise MapError(f"export destination already exists: {dest}")
    report = audit(path, m)
    if not report["valid"]:
        raise MapError("export blocked; run audit: " + json.dumps(report, ensure_ascii=False))
    # Neutral ASCII sample aliases also handle input names containing SFZ delimiters.
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        package = Path(temp)/"package"
        samples = package/"samples"
        samples.mkdir(parents=True)
        aliases = {}
        lines = []
        manifest = []
        for i, r in enumerate(m["regions"], 1):
            source = path_for(path, r)
            if source not in aliases:
                name = f"samples/take-{i:04d}.wav"
                shutil.copyfile(source, package/name)
                wave_data(package/name)
                aliases[source] = name
            name = aliases[source]
            lines.extend(["<region>", f"lokey={r['keys'][0]} hikey={r['keys'][1]}",
                          f"lovel={r['velocities'][0]} hivel={r['velocities'][1]}",
                          f"pitch_keycenter={r['root']} amp_veltrack=0 loop_mode=one_shot",
                          f"sample={name}", ""])
            manifest.append(dict(r, sample=name))
        (package/"instrument.sfz").write_text("\n".join(lines), encoding="ascii")
        save_map(package/"instrument.json", dict(m, regions=manifest), create=True)
        with (package/"keyboard.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(("lokey", "hikey", "lovel", "hivel", "region", "pitch_keycenter", "sample"))
            lookup = {r["id"]: r for r in manifest}
            for x, xx, y, yy, (rid,) in cells(m):
                writer.writerow((x, xx, y, yy, rid, lookup[rid]["root"], lookup[rid]["sample"]))
        package.rename(dest)


def compare(left_path, left, right_path, right):
    """Report where the same key and velocity will play different audio or pitch."""
    digest_cache = {}
    def keyboard(path, mapping):
        report = audit(path, mapping)
        if not report["valid"]:
            raise MapError(f"comparison requires a complete instrument: {path}: {report}")
        keys = [[None] * 128 for _ in range(128)]
        for region in mapping["regions"]:
            sample = path_for(path, region)
            if sample not in digest_cache:
                with sample.open("rb") as stream:
                    digest = hashlib.sha256()
                    for part in iter(lambda: stream.read(1 << 20), b""):
                        digest.update(part)
                    digest_cache[sample] = digest.hexdigest()
            voice = (digest_cache[sample], region["root"])
            lo, hi = region["velocities"]
            for key in range(region["keys"][0], region["keys"][1] + 1):
                keys[key][lo:hi+1] = [voice] * (hi-lo+1)
        return keys

    before = keyboard(left_path, left)
    after = keyboard(right_path, right)
    rectangles = []
    total = 0
    previous = None
    def describe(voice):
        return None if voice is None else {"wav_sha256": voice[0], "root": voice[1]}

    for key in range(128):
        runs = []
        velocity = 1
        while velocity <= 127:
            a, b = before[key][velocity], after[key][velocity]
            end = velocity
            while end < 127 and before[key][end+1] == a and after[key][end+1] == b:
                end += 1
            if a != b:
                runs.append((velocity, end, a, b))
                total += end - velocity + 1
            velocity = end + 1
        if runs and runs == previous:
            for rectangle in rectangles[-len(runs):]:
                rectangle["keys"][1] = key
        else:
            for lo, hi, a, b in runs:
                rectangles.append({"keys": [key, key], "velocities": [lo, hi],
                                   "before": describe(a), "after": describe(b)})
        previous = runs
    return {"note_on_combinations": 128 * 127, "changed": total, "rectangles": rectangles}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="cmd", required=True)
    def command(name, desc):
        sub = cmd.add_parser(name, help=desc)
        sub.add_argument("map", type=Path)
        return sub
    init = command("init", "create a new editable project")
    init.add_argument("--name", required=True)
    init.add_argument("--keys", nargs=2, type=int, required=True)
    put = command("put", "add or replace one region by ID; all region fields are required")
    put.add_argument("id")
    put.add_argument("sample", type=Path)
    put.add_argument("--keys", nargs=2, type=int, required=True)
    put.add_argument("--velocities", nargs=2, type=int, required=True)
    put.add_argument("--root", type=int, required=True)
    command("remove", "remove a region by ID").add_argument("id")
    command("audit", "show exact coverage, overlap rectangles and WAV errors")
    for name in ("probe", "preview"):
        sub = command(name, "resolve one note" if name == "probe" else "render a selected note to PCM WAV")
        sub.add_argument("key", type=int)
        sub.add_argument("velocity", type=int)
        if name == "preview":
            sub.add_argument("output", type=Path)
            sub.add_argument("--seconds", type=float, default=5.0)
    command("export", "write a portable SFZ package in a new directory").add_argument("destination", type=Path)
    command("compare", "compare playable samples and roots of two complete maps").add_argument("other", type=Path)
    a = parser.parse_args()
    try:
        if a.cmd == "init":
            save_map(a.map, dict(version=1, name=a.name, keys=a.keys, regions=[]), create=True)
            return 0
        m = read_map(a.map)
        if a.cmd == "put":
            wave_data(a.sample)
            r = dict(id=a.id, sample=Path(os.path.relpath(a.sample.resolve(), a.map.parent.resolve())).as_posix(),
                     keys=a.keys, velocities=a.velocities, root=a.root)
            m["regions"] = [q for q in m["regions"] if q["id"] != a.id] + [r]
            save_map(a.map, m)
        elif a.cmd == "remove":
            kept = [r for r in m["regions"] if r["id"] != a.id]
            if len(kept) == len(m["regions"]):
                raise MapError(f"unknown region {a.id}")
            m["regions"] = kept
            save_map(a.map, m)
        elif a.cmd == "audit":
            report = audit(a.map, m)
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return 0 if report["valid"] else 2
        elif a.cmd == "compare":
            print(json.dumps(compare(a.map, m, a.other, read_map(a.other)), indent=2))
        elif a.cmd == "export":
            export(a.map, m, a.destination)
        else:
            r, source, step = select(a.map, m, a.key, a.velocity)
            result = dict(region=r["id"], key=a.key, velocity=a.velocity, sample=r["sample"], root=r["root"],
                          semitones=a.key-r["root"], playback_rate=step)
            if a.cmd == "preview":
                if not math.isfinite(a.seconds) or not 0 < a.seconds <= 30:
                    raise MapError("--seconds must be greater than 0 and at most 30")
                result["frames"], result["sample_rate"] = render(source, a.output, step, a.seconds)
            else:
                channels, width, rate, frames, _ = wave_data(source)
                result.update(channels=channels, bit_depth=8*width, sample_rate=rate, frames=frames)
            print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (OSError, ValueError, EOFError, OverflowError) as e:
        parser.exit(2, f"reedmap: {e}\n")


if __name__ == "__main__":
    sys.exit(main())
