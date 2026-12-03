"""Read .syx through an independent FluidSynth 2.x receiver (optional verification)."""
import argparse
import ctypes as c
import ctypes.util
import csv
from pathlib import Path
import sys


def receive(data, program):
    lib = c.CDLL(ctypes.util.find_library("fluidsynth") or "libfluidsynth.so.3")
    void, integer, buf, dbl = c.c_void_p, c.c_int, c.c_char_p, c.c_double

    def bind(name, result, *args):
        fn = getattr(lib, name)
        fn.argtypes = list(args)
        fn.restype = result
        return fn

    settings = bind("new_fluid_settings", void)()
    synth = bind("new_fluid_synth", void, void)(settings)
    try:
        base = (dbl * 128)(*(n * 100 for n in range(128)))
        init = bind("fluid_synth_activate_key_tuning", integer, void, integer, integer,
                    buf, c.POINTER(dbl), integer)
        if init(synth, 0, program, b"12edo", base, 0):
            raise RuntimeError("could not initialize tuning")
        sysex = bind("fluid_synth_sysex", integer, void, buf, integer, void, void,
                     c.POINTER(integer), integer)
        for payload in data.split(b"\xf7")[:-1]:
            if payload[:1] != b"\xf0":
                raise ValueError("invalid SysEx start")
            handled = integer()
            if sysex(synth, payload[1:], len(payload)-1, None, None, c.byref(handled), 0) or not handled.value:
                raise ValueError("FluidSynth declined frame")
        out = (dbl * 128)()
        dump = bind("fluid_synth_tuning_dump", integer, void, integer, integer, void,
                    integer, c.POINTER(dbl))
        if dump(synth, 0, program, None, 0, out):
            raise RuntimeError("no tuning in receiver memory")
        return list(out)
    finally:
        bind("delete_fluid_synth", None, void)(synth)
        bind("delete_fluid_settings", None, void)(settings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("syx", type=Path)
    parser.add_argument("--program", type=int, default=0)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    values = receive(args.syx.read_bytes(), args.program)
    if args.audit:
        with args.audit.open() as f:
            rows = list(csv.DictReader(f))
        errors = []
        for row in rows:
            key = int(row["key"])
            expected = float(row["decoded_midi"]) * 100 if row["status"] == "tuned" else key * 100
            errors.append(abs(values[key]-expected))
        print(f"FluidSynth bank 0 / program {args.program}, {len(rows)} keys; largest difference {max(errors):.9f} cent")
        sys.exit(int(max(errors) > 1e-7 or len(rows) != 128))
    for key in [60, 61, 62]:
        print(f"key={key} receiver_cents_ABOVE_MIDI0={values[key]:.6f}")
