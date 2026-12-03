"""Optional interoperability check; independently synthesize SMF using system FluidSynth."""
import argparse
import ctypes as c
import ctypes.util
import json
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("midi")
p.add_argument("soundfont")
args = p.parse_args()
lib = c.CDLL(ctypes.util.find_library("fluidsynth") or "libfluidsynth.so.3")


def signature(name, result, *args):
    fn = getattr(lib, name)
    fn.argtypes, fn.restype = args, result
    return fn


ptr, string, num = c.c_void_p, c.c_char_p, c.c_int
settings = signature("new_fluid_settings",ptr)()
signature("fluid_settings_setstr",num,ptr,string,string)(settings,b"player.timing-source",b"sample")
signature("fluid_settings_setnum",num,ptr,string,c.c_double)(settings,b"synth.sample-rate",22050)
synth = signature("new_fluid_synth",ptr,ptr)(settings)
player = signature("new_fluid_player",ptr,ptr)(synth)
try:
    sf = signature("fluid_synth_sfload",num,ptr,string,num)(synth,bytes(Path(args.soundfont)),1)
    assert sf >= 0, "SoundFont failed to load"
    assert signature("fluid_player_add",num,ptr,string)(player,bytes(Path(args.midi))) == 0
    assert signature("fluid_player_play",num,ptr)(player) == 0
    status = signature("fluid_player_get_status",num,ptr)
    render = signature("fluid_synth_write_s16",num,ptr,num,ptr,num,num,ptr,num,num)
    buf = (c.c_int16 * 1024)()
    peak = 0
    blocks = 0
    while status(player) != 3 and blocks < 30000:
        assert render(synth,512,buf,0,2,buf,1,2) == 0
        peak = max(peak,max(buf),-min(buf))
        blocks += 1
    assert status(player)==3 and peak>0, "playback did not finish or was silent"
    print(json.dumps(dict(player="libfluidsynth",soundfont=Path(args.soundfont).name,
                          frames_rendered=blocks*512,rate=22050,peak=peak,player_status="done"),indent=2))
finally:
    signature("delete_fluid_player",None,ptr)(player)
    signature("delete_fluid_synth",None,ptr)(synth)
    signature("delete_fluid_settings",None,ptr)(settings)
