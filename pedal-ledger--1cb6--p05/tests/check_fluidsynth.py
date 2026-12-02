"""Optional independent SMF channel-message decoder check, using FluidSynth 2.x."""
import ctypes as c
from ctypes.util import find_library
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from smf import parse


def check(paths):
    name = find_library("fluidsynth")
    if not name:
        raise SystemExit("Optional check requires libfluidsynth 2.x")
    lib = c.CDLL(name)
    ptr, integer, string = c.c_void_p, c.c_int, c.c_char_p

    def fn(symbol, result, *args):
        function = getattr(lib, symbol)
        function.restype, function.argtypes = result, args
        return function

    callback = c.CFUNCTYPE(integer, ptr, ptr)
    settings = fn("new_fluid_settings", ptr)()
    fn("fluid_settings_setstr", integer, ptr,string,string)(settings,b"player.timing-source",b"sample")
    synth = fn("new_fluid_synth", ptr, ptr)(settings)
    create = fn("new_fluid_player", ptr, ptr)
    add = fn("fluid_player_add_mem", integer, ptr,ptr,c.c_size_t)
    listen = fn("fluid_player_set_playback_callback", integer, ptr,callback,ptr)
    play = fn("fluid_player_play", integer, ptr)
    render = fn("fluid_synth_write_s16", integer, ptr,integer,ptr,integer,integer,ptr,integer,integer)
    attr = {a:fn("fluid_midi_event_get_"+a, integer, ptr)
            for a in ("type","channel","key","velocity","control","value")}
    print("FluidSynth", fn("fluid_version_str", string)().decode())
    frames = 256
    samples = (c.c_int16 * (frames*2))()
    try:
        for path in paths:
            data = path.read_bytes()
            _, _, _, events = parse(data)
            expected = []
            for e in events:
                if e.kind in ("on","off"):
                    expected.append((e.kind, e.channel, e.data[0], e.data[1] if e.kind=="on" else 0))
                elif e.kind == "cc" and e.data[0] == 64:
                    expected.append(("cc", e.channel, 64, e.data[1]))
            decoded = []

            @callback
            def capture(_, event):
                t = attr["type"](event)
                channel = attr["channel"](event) + 1
                if t in (128,144):
                    vel = attr["velocity"](event)
                    decoded.append(("on" if t == 144 and vel else "off", channel,
                                    attr["key"](event), vel if t == 144 and vel else 0))
                elif t == 176 and attr["control"](event) == 64:
                    decoded.append(("cc", channel, 64, attr["value"](event)))
                return 0

            player = create(synth)
            try:
                assert add(player, data, len(data)) == 0
                assert listen(player, capture, None) == 0 and play(player) == 0
                for _ in range(1500):  # 8.7s at default 44.1k, exceeds both fixtures
                    assert render(synth,frames,samples,0,2,samples,1,2) == 0
                assert decoded == expected, (decoded,expected)
                print(path.name, len(expected), "ordered note-on/off + CC64 messages agree")
            finally:
                fn("delete_fluid_player", None, ptr)(player)
    finally:
        fn("delete_fluid_synth", None, ptr)(synth)
        fn("delete_fluid_settings", None, ptr)(settings)


if __name__ == "__main__":
    check([root / "examples" / (name+".mid") for name in ("study","boundary")])
