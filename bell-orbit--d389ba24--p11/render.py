"""Offline MIDI audition using libfluidsynth 2.x or 3.x and a user-selected GM bank."""
import argparse
import ctypes as C
from ctypes.util import find_library
import os
from pathlib import Path
import tempfile

def render(midi, bank, dest):
    if dest.exists():
        raise ValueError(f"Destination exists: {dest}")
    if not midi.is_file() or not bank.is_file():
        raise ValueError("MIDI input and soundfont must exist")
    lib=C.CDLL(find_library('fluidsynth') or 'libfluidsynth.so.3')
    p=C.c_void_p
    s=C.c_char_p
    i=C.c_int
    def bind(name,result,*args):
        f=getattr(lib,name)
        f.restype=result
        f.argtypes=list(args)
        return f
    settings=bind('new_fluid_settings',p)()
    synth=player=renderer=None
    if not settings:
        raise RuntimeError("Cannot initialize settings")
    try:
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            wav=Path(tmp)/'render.wav'
            string=bind('fluid_settings_setstr',i,p,s,s)
            for key,val in [(b'player.timing-source',b'sample'),(b'audio.file.name',os.fsencode(wav)),(b'audio.file.type',b'wav')]:
                if string(settings,key,val)!=0:
                    raise RuntimeError(f"Unsupported setting {key!r}")
            synth=bind('new_fluid_synth',p,p)(settings)
            if not synth or bind('fluid_synth_sfload',i,p,s,i)(synth,os.fsencode(bank),1)<0:
                raise RuntimeError("Cannot load soundfont")
            player=bind('new_fluid_player',p,p)(synth)
            if not player or bind('fluid_player_add',i,p,s)(player,os.fsencode(midi))!=0:
                raise RuntimeError("Cannot load MIDI")
            renderer=bind('new_fluid_file_renderer',p,p)(synth)
            if not renderer or bind('fluid_player_play',i,p)(player)!=0:
                raise RuntimeError("Cannot start offline rendering")
            status=bind('fluid_player_get_status',i,p)
            process=bind('fluid_file_renderer_process_block',i,p)
            while status(player)==1:
                if process(renderer)!=0:
                    raise RuntimeError("Rendering failed")
            if status(player)!=3:
                raise RuntimeError("Playback did not finish")
            bind('delete_fluid_file_renderer',None,p)(renderer)
            renderer=None
            wav.rename(dest)
    finally:
        for name,obj in [('file_renderer',renderer),('player',player),('synth',synth),('settings',settings)]:
            if obj:
                bind('delete_fluid_'+name,None,p)(obj)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('midi','bank','output'):
        cli.add_argument(name,type=Path)
    args=cli.parse_args()
    try:
        render(args.midi,args.bank,args.output)
    except (ValueError,OSError,RuntimeError) as e:
        cli.exit(2,f"render: {e}\n")
