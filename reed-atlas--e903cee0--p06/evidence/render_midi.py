"""Optional native playback check. Usage: python render_midi.py score.mid gm.sf2 output.wav"""
import ctypes as C
from ctypes.util import find_library
import sys

mid, bank, wav = [v.encode() for v in sys.argv[1:]]
lib = C.CDLL(find_library("fluidsynth"))
P, I, S = C.c_void_p, C.c_int, C.c_char_p


def bind(name, result, *args):
    fn = getattr(lib,name)
    fn.restype = result
    fn.argtypes = args
    return fn


settings = bind("new_fluid_settings",P)()
setstr = bind("fluid_settings_setstr",I,P,S,S)
setstr(settings,b"audio.file.name",wav)
setstr(settings,b"player.timing-source",b"sample")
synth = bind("new_fluid_synth",P,P)(settings)
assert bind("fluid_synth_sfload",I,P,S,I)(synth,bank,1) >= 0
player = bind("new_fluid_player",P,P)(synth)
assert bind("fluid_player_add",I,P,S)(player,mid) == 0
renderer = bind("new_fluid_file_renderer",P,P)(synth)
assert renderer
assert bind("fluid_player_play",I,P)(player)==0
status = bind("fluid_player_get_status",I,P)
block = bind("fluid_file_renderer_process_block",I,P)
for _ in range(2_000_000):
    if status(player) != 1:
        break
    assert block(renderer)==0
else:
    raise RuntimeError("native player did not reach end of track")
for what,handle in (("file_renderer",renderer),("player",player),("synth",synth),("settings",settings)):
    bind("delete_fluid_"+what,None,P)(handle)
