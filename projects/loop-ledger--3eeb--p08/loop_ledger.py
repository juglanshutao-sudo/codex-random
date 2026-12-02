"""Edit sampler loops without touching PCM or ancillary RIFF chunks."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile

from riff import Chunk, WaveError, chunks, encode_sampler, geometry, sampler, serialize, unique

VERSION = "loop-ledger/1"
MODES = ("forward", "alternating", "backward")
FIELDS = ("id", "mode", "start_frame", "end_frame_inclusive", "fraction", "play_count")
UINT_MAX = 2**32 - 1


def identity(parts):
    rate, frames = geometry(parts)
    fmt = unique(parts, b"fmt ")
    info = dict(rate=rate, frames=frames, channels=struct.unpack_from("<H", fmt, 2)[0],
                bits=struct.unpack_from("<H", fmt, 14)[0],
                pcm_sha256=sha256(unique(parts, b"data")).hexdigest())
    if struct.unpack_from("<H", fmt)[0] == 0xfffe:
        info["valid_bits"], info["channel_mask"] = struct.unpack_from("<HI", fmt, 18)
    return info


def definition(parts):
    info = identity(parts)
    smpl = sampler(parts)
    header, entries, _ = smpl or ((0, 0, round(1e9 / info["rate"]), 60, 0, 0, 0), [], b"")
    loops = []
    for entry in entries:
        row = dict(zip(FIELDS, entry))
        if row["mode"] < len(MODES):
            row["mode"] = MODES[row["mode"]]
        loops.append(row)
    return dict(schema=VERSION, source=info, unity_note=header[3], pitch_fraction=header[4],
                loops=loops)


def keys(value, expected, name):
    if not isinstance(value, dict) or set(value) != set(expected):
        raise WaveError(f"{name} requires exactly these fields: {', '.join(expected)}")


def uint(value, name, maximum=UINT_MAX):
    if type(value) is not int or not 0 <= value <= maximum:
        raise WaveError(f"{name} must be an integer in 0..{maximum}")
    return value


def loop_tuple(row, frames):
    keys(row, FIELDS, "loop")
    mode = row["mode"]
    if isinstance(mode, str):
        if mode not in MODES:
            raise WaveError(f"unrecognized loop mode: {mode}")
        mode = MODES.index(mode)
    values = tuple(uint(mode if key == "mode" else row[key], key) for key in FIELDS)
    if not values[2] <= values[3] < frames:
        raise WaveError(f"loop must satisfy 0 <= start <= inclusive end < {frames} frames")
    return values


def apply_definition(parts, doc):
    current = definition(parts)
    keys(doc, current, "definition")
    if doc["schema"] != VERSION:
        raise WaveError("unsupported definition schema")
    if json.dumps(doc["source"], sort_keys=True) != json.dumps(current["source"], sort_keys=True):
        raise WaveError("source geometry or PCM fingerprint mismatch")
    note = uint(doc["unity_note"], "unity_note", 127)
    tuning = uint(doc["pitch_fraction"], "pitch_fraction")
    if not isinstance(doc["loops"], list):
        raise WaveError("loops must be an array")
    entries = [loop_tuple(row, current["source"]["frames"]) for row in doc["loops"]]
    old = sampler(parts)
    header, _, extra = old or ((0, 0, round(1e9 / current["source"]["rate"]), 60, 0, 0, 0), [], b"")
    payload = encode_sampler((*header[:3], note, tuning, *header[5:]), entries, extra)
    result = list(parts)
    if old is not None:
        index = next(i for i, p in enumerate(parts) if p.kind == b"smpl")
        result[index] = Chunk(b"smpl", payload, parts[index].padding)
    else:
        index = next(i for i, p in enumerate(parts) if p.kind == b"data")
        result.insert(index, Chunk(b"smpl", payload))
    return result


def verify(original, edited, expected=None):
    source = definition(original)
    target = definition(edited)
    first = [p for p in original if p.kind != b"smpl"]
    second = [p for p in edited if p.kind != b"smpl"]
    if first != second:
        raise WaveError("non-smpl chunk order, payload or padding changed")
    if not any(p.kind == b"smpl" for p in edited):
        raise WaveError("edited WAV has no smpl chunk")
    if sampler(original):
        if [p.kind for p in original] != [p.kind for p in edited]:
            raise WaveError("smpl chunk moved")
    # Reconstruct the authorized block from the source. This checks the opaque
    # sampler tail, manufacturer fields and original smpl pad as well as loops.
    wanted = apply_definition(original, target if expected is None else expected)
    if wanted != edited:
        raise WaveError("edited WAV differs from expected sampler metadata or layout")
    return dict(result="verified", unchanged_chunks=len(first), pcm_sha256=source["source"]["pcm_sha256"],
                loops=len(target["loops"]))


def regions(parts):
    doc = definition(parts)
    rate = doc["source"]["rate"]
    rows = ["loop_index\tid\tmode\tstart_frame\tend_inclusive\tstop_exclusive\tframes\tstart_seconds\tstop_seconds"]
    for index, row in enumerate(doc["loops"]):
        _, _, start, end, _, _ = loop_tuple(row, doc["source"]["frames"])
        stop = end + 1
        rows.append("\t".join(map(str, (index, row["id"], row["mode"], start, end, stop, stop-start,
                                       f"{start/rate:.9f}", f"{stop/rate:.9f}"))))
    return "\n".join(rows) + "\n"


def reverse_frames(block, stride):
    # Reverse interleaved frames while preserving every byte within each frame.
    out = bytearray(len(block))
    for byte in range(stride):
        out[byte::stride] = block[byte::stride][::-1]
    return bytes(out)


def render(parts, index, cycles):
    doc = definition(parts)
    if not 0 <= index < len(doc["loops"]):
        raise WaveError("loop index outside available loops (zero-based)")
    if cycles < 1:
        raise WaveError("cycles must be positive")
    _, mode, start, end, fraction, _ = loop_tuple(doc["loops"][index], doc["source"]["frames"])
    if mode not in range(3) or fraction:
        raise WaveError("preview supports integral-frame forward, alternating or backward loops")
    fmt = unique(parts, b"fmt ")
    stride = struct.unpack_from("<H", fmt, 12)[0]
    n = end - start + 1
    cycle_frames = 2*n-2 if mode == 1 and n > 1 else n
    if cycle_frames * cycles * stride > 128 * 1024**2:
        raise WaveError("preview exceeds 128 MiB; reduce cycles or interval")
    block = unique(parts, b"data")[start*stride:(end+1)*stride]
    if mode == 1:
        block += reverse_frames(block[stride:-stride], stride)
    elif mode == 2:
        block = reverse_frames(block, stride)
    return serialize([Chunk(b"fmt ", fmt), Chunk(b"data", block * cycles)])


def fresh_file(path, data):
    # Publish a complete file, atomically failing if another writer got there.
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".loop-ledger-", delete=False) as file:
        tmp = file.name
    try:
        with open(tmp, "wb") as handle:
            handle.write(data)
        try:
            os.link(tmp, path)
        except FileExistsError:
            raise WaveError(f"output already exists: {path}") from None
    finally:
        os.unlink(tmp)


def read_definition(path):
    def distinct(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise WaveError(f"duplicate JSON key: {key}")
            result[key] = value
        return result
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=distinct)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect", help="inspect or export editable JSON")
    inspect.add_argument("source", type=Path)
    inspect.add_argument("-o", "--output", type=Path)
    table = sub.add_parser("regions", help="export loop intervals as TSV, with inclusive and exclusive endpoints")
    table.add_argument("source", type=Path)
    table.add_argument("-o", "--output", type=Path)
    apply = sub.add_parser("apply", help="save edited metadata into a new WAV")
    apply.add_argument("source", type=Path)
    apply.add_argument("definition", type=Path)
    apply.add_argument("output", type=Path)
    check = sub.add_parser("verify", help="compare the two WAV files byte-for-byte outside edited fields")
    check.add_argument("source", type=Path)
    check.add_argument("edited", type=Path)
    check.add_argument("--definition", type=Path, help="also match exactly the requested loop and tuning fields")
    play = sub.add_parser("render", help="save a loop-only finite audition WAV")
    play.add_argument("source", type=Path)
    play.add_argument("output", type=Path)
    play.add_argument("--loop", type=int, default=0, help="zero-based list index")
    play.add_argument("--cycles", type=int, default=4)
    args = parser.parse_args()
    try:
        parts = chunks(args.source.read_bytes())
        if args.command in ("inspect", "regions"):
            if args.command == "regions":
                output = regions(parts)
            else:
                output = json.dumps(definition(parts), ensure_ascii=False, indent=2) + "\n"
            if args.output:
                fresh_file(args.output, output.encode())
            else:
                print(output, end="")
        elif args.command == "apply":
            plan = read_definition(args.definition)
            blob = serialize(apply_definition(parts, plan))
            report = verify(parts, chunks(blob), plan)
            fresh_file(args.output, blob)
            print(json.dumps(report))
        elif args.command == "verify":
            expected = read_definition(args.definition) if args.definition else None
            print(json.dumps(verify(parts, chunks(args.edited.read_bytes()), expected)))
        else:
            fresh_file(args.output, render(parts, args.loop, args.cycles))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"loop-ledger: {exc}\n")


if __name__ == "__main__":
    main()
