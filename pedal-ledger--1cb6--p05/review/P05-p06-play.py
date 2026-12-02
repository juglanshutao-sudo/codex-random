"""Headless FluidSynth audition: decode SMF through independent player and soundfont."""
from ctypes import CDLL, c_void_p as P, c_int as I, c_char_p as S, c_short
from ctypes.util import find_library
import sys
lib=CDLL(find_library('fluidsynth'))
def fn(name, result, *args):
    func=getattr(lib,name)
    func.restype=result
    func.argtypes=args
    return func
st=fn('new_fluid_settings',P)()
fn('fluid_settings_setstr',I,P,S,S)(st,b'player.timing-source',b'sample')
synth=fn('new_fluid_synth',P,P)(st)
assert fn('fluid_synth_sfload',I,P,S,I)(synth,b'/usr/share/sounds/sf2/default-GM.sf2',1) >= 0
pl=fn('new_fluid_player',P,P)(synth)
assert fn('fluid_player_add',I,P,S)(pl,sys.argv[1].encode()) == 0
assert fn('fluid_player_play',I,P)(pl) == 0
write=fn('fluid_synth_write_s16',I,P,I,P,I,I,P,I,I)
samples=(c_short*2048)()
peak=0
for _ in range(250):
    assert write(synth,1024,samples,0,2,samples,1,2)==0
    peak=max(peak,max(map(abs,samples)))
print('FluidSynth rendered 256000 stereo frames; peak signed 16-bit',peak)
assert peak>100
for name,obj in [('delete_fluid_player',pl),('delete_fluid_synth',synth),('delete_fluid_settings',st)]:
    fn(name,None,P)(obj)
