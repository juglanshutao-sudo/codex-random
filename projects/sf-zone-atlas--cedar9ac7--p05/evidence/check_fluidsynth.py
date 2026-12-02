"""Optional differential check. Requires the system FluidSynth shared library."""
import argparse
import ctypes as c
import ctypes.util
from hashlib import file_digest
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from atlas import Bank, matches


def compare(path):
    ptr, integer = c.c_void_p, c.c_int
    lib = c.CDLL(ctypes.util.find_library("fluidsynth") or "libfluidsynth.so.3")

    def bind(name, result, *params):
        fn = getattr(lib, name)
        fn.restype, fn.argtypes = result, params
        return fn

    create_settings = bind("new_fluid_settings", ptr)
    create_synth = bind("new_fluid_synth", ptr, ptr)
    load = bind("fluid_synth_sfload", integer, ptr, c.c_char_p, integer)
    select = bind("fluid_synth_program_select", integer, ptr, integer, integer, integer, integer)
    silence = bind("fluid_synth_all_sounds_off", integer, ptr, integer)
    render = bind("fluid_synth_write_float", integer, ptr, integer, ptr, integer, integer, ptr, integer, integer)
    note_on = bind("fluid_synth_noteon", integer, ptr, integer, integer, integer)
    list_voices = bind("fluid_synth_get_voicelist", None, ptr, c.POINTER(ptr), integer, integer)
    free_synth = bind("delete_fluid_synth", None, ptr)
    free_settings = bind("delete_fluid_settings", None, ptr)
    version = bind("fluid_version_str", c.c_char_p)().decode()
    bank = Bank(path)
    checks, mismatches = [], []
    settings = create_settings()
    synth = create_synth(settings)
    try:
        font = load(synth, str(path).encode(), 1)
        if font < 0:
            raise ValueError("FluidSynth rejected this bank")
        for i, (b, p, label) in enumerate(bank.presets):
            if select(synth,0,font,b,p) != 0:
                raise ValueError(f"could not select {b}:{p}")
            regions = list(bank.regions(i))
            for key, vel in [(0,1),(38,64),(59,10),(60,10),(72,69),(72,70),(72,120),(127,127)]:
                silence(synth,0)
                audio=(c.c_float*128)()
                render(synth,64,audio,0,2,audio,1,2)
                note_on(synth,0,key,vel)
                voices=(ptr*256)()
                list_voices(synth,voices,256,-1)
                observed=sum(bool(v) for v in voices)
                predicted=len(matches(regions,key,vel))
                row=[b,p,key,vel,predicted,observed]
                checks.append(row)
                if predicted != observed:
                    mismatches.append(row)
    finally:
        free_synth(synth)
        free_settings(settings)
    with open(path,"rb") as f:
        digest=file_digest(f,"sha256").hexdigest()
    return dict(font=path.name,sha256=digest,fluidsynth=version,
                columns=["bank","program","key","velocity","atlas_paths","engine_voices"],
                compared=len(checks),mismatches=mismatches,observations=checks)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sf2",type=Path)
    args=parser.parse_args()
    result=compare(args.sf2)
    print(json.dumps(result,separators=(",",":")))
    sys.exit(bool(result["mismatches"]))
