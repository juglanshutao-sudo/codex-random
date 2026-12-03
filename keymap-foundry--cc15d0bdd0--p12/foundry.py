"""Build, decode or audition a MIDI Tuning Standard single-note change stream."""
import argparse
import csv
from dataclasses import replace
import io
import math
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from mts_read import read_stream
from scala_map import read_keyboard, read_scale


def table(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def encode(midi):
    maximum = ((1 << 21) - 2) / 16384
    if not 0 <= midi <= maximum:
        raise ValueError(f"target MIDI pitch {midi:.9f} outside representable interval [0,{maximum}]")
    code = math.floor(midi * 16384 + 0.5)
    return bytes([code >> 14, code >> 7 & 127, code & 127])


def compile_map(scale, kb, device, program, chunk):
    kb.validate()
    if not (0 <= device <= 127 and 0 <= program <= 127 and 1 <= chunk <= 127):
        raise ValueError("device/program must be 0..127; chunk must be 1..127")
    reference = kb.location(kb.reference, scale)[3]
    if reference is None:
        raise ValueError(f"reference key {kb.reference} falls on an unmapped x slot")
    absolute = 69 + 12 * (math.log2(kb.hz) - math.log2(440))
    entries, rows = [], []
    for key in range(128):
        cycle, slot, mapped_degree, cents = kb.location(key, scale)
        row = dict(key=key, status="outside", cycle=cycle, slot=slot,
                   degree=kb.slots[slot] if kb.slots else slot, mapped_degree=mapped_degree,
                   target_hz=None, target_midi=None, word=None, decoded_midi=None,
                   decoded_hz=None, error_cents=None)
        rows.append(row)
        if not kb.first <= key <= kb.last:
            continue
        if cents is None:
            row["status"] = "hole"
            continue
        midi = absolute + (cents-reference)/100
        try:
            word = encode(midi)
        except ValueError as err:
            raise ValueError(f"key {key}: {err}; narrow the KBM range or change reference Hz") from err
        entries.append(bytes([key])+word)
        row.update(status="tuned", target_midi=midi, target_hz=440*2**((midi-69)/12))
    if not entries:
        raise ValueError("no mapped keys inside KBM range")
    chunks = [entries[i:i+chunk] for i in range(0, len(entries), chunk)]
    stream = b"".join(bytes([240,127,device,8,2,program,len(batch)])+b"".join(batch)+b"\xf7"
                      for batch in chunks)
    for item in read_stream(stream):
        row = rows[item["key"]]
        row.update(word=item["word"], decoded_midi=item["decoded_midi"],
                   decoded_hz=item["decoded_hz"], error_cents=100*(item["decoded_midi"]-row["target_midi"]))
    return stream, rows


def build(args):
    scale = read_scale(args.scl)
    kb = read_keyboard(args.kbm)
    overrides = {k: getattr(args,k) for k in ("reference","hz","stride") if getattr(args,k) is not None}
    kb = replace(kb, **overrides)
    data, rows = compile_map(scale, kb, args.device, args.program, args.chunk)
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out) as tmp:
        stage = Path(tmp)
        (stage/"tuning.syx").write_bytes(data)
        (stage/"keys.csv").write_text(table(rows), encoding="utf-8")
        for name in ("tuning.syx","keys.csv"):
            os.replace(stage/name, args.out/name)
    errors = [abs(r["error_cents"]) for r in rows if r["status"]=="tuned"]
    print(f"{scale.name}: {len(errors)} keys, {len(data)} SysEx bytes, max error {max(errors):.8f} cents")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    b = sub.add_parser("build", help="map a Scala pair to tuning.syx and keys.csv")
    b.add_argument("scl", type=Path)
    b.add_argument("kbm", type=Path)
    b.add_argument("out", type=Path)
    b.add_argument("--reference", type=int, help="MIDI reference key, independent of middle")
    b.add_argument("--hz", type=float, help="frequency of reference key")
    b.add_argument("--stride", type=int, help="formal octave scale degree (0 = SCL period)")
    b.add_argument("--program", type=int, default=0)
    b.add_argument("--device", type=int, default=127)
    b.add_argument("--chunk", type=int, default=32, help="changes per SysEx frame (1..127)")
    b.set_defaults(run=build)
    d = sub.add_parser("decode", help="write wire fields as CSV to stdout")
    d.add_argument("syx", type=Path)
    d.set_defaults(run=lambda a: sys.stdout.write(table(list(read_stream(a.syx.read_bytes())))))
    a = sub.add_parser("play-score", help="render a timed key score through a decoded SysEx tuning")
    a.add_argument("syx", type=Path)
    a.add_argument("score", type=Path)
    a.add_argument("wav", type=Path)
    a.add_argument("--bpm", type=float, default=100)
    from audition import render
    a.set_defaults(run=render)
    args = p.parse_args()
    try:
        args.run(args)
    except (ValueError, OSError, OverflowError, csv.Error) as e:
        p.exit(2, f"foundry: {e}\n")


if __name__ == "__main__":
    main()
