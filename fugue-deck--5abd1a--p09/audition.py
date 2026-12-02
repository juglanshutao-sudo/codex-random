#!/usr/bin/env python3
"""Render an SMF through FluidSynth's sample-clock player into a stereo WAV."""
import argparse
import ctypes as c
import ctypes.util
import os
import sys
import tempfile
import wave
from contextlib import ExitStack
from pathlib import Path


def render(midi, soundfont, wav, seconds_limit):
    # File renderer drives the MIDI player using the audio sample clock. No sound device.
    library = ctypes.util.find_library("fluidsynth")
    if not library:
        raise ValueError("install FluidSynth 2.x (libfluidsynth3 on Debian)")
    lib = c.CDLL(library)
    p, s, i, d = c.c_void_p, c.c_char_p, c.c_int, c.c_double

    def bind(name, result, *args):
        f = getattr(lib, name)
        f.restype, f.argtypes = result, list(args)
        return f

    for fn, ret, args in [
        ("new_fluid_settings",p,()), ("delete_fluid_settings",None,(p,)),
        ("fluid_settings_setstr",i,(p,s,s)), ("fluid_settings_setnum",i,(p,s,d)),
        ("new_fluid_synth",p,(p,)), ("delete_fluid_synth",None,(p,)),
        ("fluid_synth_sfload",i,(p,s,i)), ("new_fluid_player",p,(p,)),
        ("delete_fluid_player",None,(p,)), ("fluid_player_add",i,(p,s)),
        ("fluid_player_play",i,(p,)), ("fluid_player_get_status",i,(p,)),
        ("fluid_player_get_total_ticks",i,(p,)),
        ("new_fluid_file_renderer",p,(p,)), ("delete_fluid_file_renderer",None,(p,)),
        ("fluid_file_renderer_process_block",i,(p,)), ("fluid_synth_get_internal_bufsize",i,(p,))
    ]:
        bind(fn, ret, *args)

    def ok(result, action):
        if result < 0:
            raise ValueError(f"FluidSynth could not {action}")

    with ExitStack() as stack:
        def resource(typ, *args):
            obj = getattr(lib, "new_fluid_" + typ)(*args)
            if not obj:
                raise ValueError(f"could not open FluidSynth {typ}")
            stack.callback(getattr(lib, "delete_fluid_" + typ), obj)
            return obj

        settings = resource("settings")
        for key, value in [(b"player.timing-source", b"sample"), (b"audio.file.name", os.fsencode(wav)),
                           (b"audio.file.type", b"wav"), (b"audio.file.format", b"s16")]:
            ok(lib.fluid_settings_setstr(settings, key, value), "set " + key.decode())
        rate = 32000
        ok(lib.fluid_settings_setnum(settings, b"synth.sample-rate", rate), "set sample rate")
        synth = resource("synth", settings)
        ok(lib.fluid_synth_sfload(synth, os.fsencode(soundfont), 1), "load soundfont")
        player = resource("player", synth)
        ok(lib.fluid_player_add(player, os.fsencode(midi)), "load MIDI")
        renderer = resource("file_renderer", synth)
        ok(lib.fluid_player_play(player), "start player")
        step = lib.fluid_synth_get_internal_bufsize(synth)
        frames = 0
        while lib.fluid_player_get_status(player) == 1:
            ok(lib.fluid_file_renderer_process_block(renderer), "render block")
            frames += step
            if frames > seconds_limit * rate:
                raise ValueError(f"render exceeds {seconds_limit} seconds (increase --limit)")
        if not frames or lib.fluid_player_get_total_ticks(player) <= 0:
            raise ValueError("MIDI has no readable timed sequence")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("midi", type=Path)
    parser.add_argument("wav", type=Path)
    parser.add_argument("--soundfont", type=Path,
                        default=Path("/usr/share/sounds/sf2/default-GM.sf2"))
    parser.add_argument("--limit", type=int, default=600, help="maximum output seconds, including decay")
    args = parser.parse_args()
    try:
        if args.wav.suffix.lower() != ".wav" or args.wav.resolve() in {args.midi.resolve(), args.soundfont.resolve()}:
            raise ValueError("use a separate .wav output")
        if not args.soundfont.is_file() or not args.midi.is_file() or args.limit < 1:
            raise ValueError("supply an existing .mid, a readable soundfont and a positive limit")
        # A failed render preserves the previously published audition.
        with tempfile.TemporaryDirectory(dir=args.wav.parent) as tmp:
            target = Path(tmp, "audio.wav")
            render(args.midi, args.soundfont, target, args.limit)
            with wave.open(str(target)) as fp:
                print(f"{fp.getnframes()} frames at {fp.getframerate()} Hz, {fp.getnchannels()} channels")
            os.replace(target, args.wav)
    except (OSError, ValueError, wave.Error) as err:
        parser.exit(2, f"audition: {err}\n")


if __name__ == "__main__":
    main()
