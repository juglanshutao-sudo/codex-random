"""Optional offline GM rendering. Needs libfluidsynth, ffmpeg and a local GM SF2."""
import argparse
import ctypes as c
from ctypes.util import find_library
import os
from pathlib import Path
import subprocess
import tempfile


def render(midi, ogg, sf2):
    fs = c.CDLL(find_library("fluidsynth") or "libfluidsynth.so.3")
    def api(name, result, *params):
        f = getattr(fs, name)
        f.restype, f.argtypes = result, params
        return f
    ptr, s, n = c.c_void_p, c.c_char_p, c.c_int
    settings = api("new_fluid_settings", ptr)()
    synth = player = renderer = None
    try:
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.fsencode(Path(tmp) / "mix.wav")
            setstr = api("fluid_settings_setstr", n, ptr, s, s)
            setstr(settings, b"audio.file.name", wav)
            setstr(settings, b"audio.file.type", b"wav")
            setstr(settings, b"player.timing-source", b"sample")
            synth = api("new_fluid_synth", ptr, ptr)(settings)
            if api("fluid_synth_sfload", n, ptr, s, n)(synth, os.fsencode(sf2), 1) < 0:
                raise ValueError("unable to load soundfont")
            player = api("new_fluid_player", ptr, ptr)(synth)
            if api("fluid_player_add", n, ptr, s)(player, os.fsencode(midi)) != 0:
                raise ValueError("unable to add SMF")
            renderer = api("new_fluid_file_renderer", ptr, ptr)(synth)
            if not renderer or api("fluid_player_play", n, ptr)(player) != 0:
                raise ValueError("unable to start offline renderer")
            block = api("fluid_file_renderer_process_block", n, ptr)
            status = api("fluid_player_get_status", n, ptr)
            while status(player) == 1:
                if block(renderer) != 0:
                    raise ValueError("render block failed")
            api("delete_fluid_file_renderer", None, ptr)(renderer)
            renderer = None
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.fsdecode(wav),
                            "-t", "3.2", "-c:a", "libvorbis", "-q:a", "5", str(ogg)], check=True)
    finally:
        for entry, handle in [("delete_fluid_file_renderer", renderer), ("delete_fluid_player", player),
                              ("delete_fluid_synth", synth), ("delete_fluid_settings", settings)]:
            if handle:
                api(entry, None, ptr)(handle)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("midi", type=Path)
    cli.add_argument("ogg", type=Path)
    cli.add_argument("--sf2", default="/usr/share/sounds/sf2/TimGM6mb.sf2")
    args = cli.parse_args()
    render(args.midi, args.ogg, args.sf2)
