"""Independent inspection of the three published fixtures (Linux libsndfile)."""
import ctypes as c
from ctypes.util import find_library
from hashlib import sha256
import json
from pathlib import Path
import struct
import wave

FIXTURES = Path(__file__).resolve().parents[1] / "examples"


class AudioInfo(c.Structure):
    _fields_ = [("frames", c.c_int64)] + [(field, c.c_int) for field in
               ("rate", "channels", "format", "sections", "seekable")]


class Loop(c.Structure):
    _fields_ = [("mode", c.c_int), ("start", c.c_uint), ("end", c.c_uint), ("count", c.c_uint)]


class Instrument(c.Structure):
    _fields_ = [("gain", c.c_int), ("note", c.c_byte), ("detune", c.c_byte), ("velocity_lo", c.c_byte),
                ("velocity_hi", c.c_byte), ("key_lo", c.c_byte), ("key_hi", c.c_byte),
                ("nloops", c.c_int), ("loops", Loop * 16)]


def inspect_sampler(path):
    lib = c.CDLL(find_library("sndfile") or "libsndfile.so.1")
    lib.sf_open.argtypes = (c.c_char_p, c.c_int, c.POINTER(AudioInfo))
    lib.sf_open.restype = c.c_void_p
    lib.sf_command.argtypes = (c.c_void_p, c.c_int, c.c_void_p, c.c_int)
    lib.sf_close.argtypes = (c.c_void_p,)
    lib.sf_version_string.restype = c.c_char_p
    info, inst = AudioInfo(), Instrument()
    f = lib.sf_open(bytes(path), 0x10, c.byref(info))
    assert f, "sf_open failed"
    try:
        assert lib.sf_command(f, 0x10D0, c.byref(inst), c.sizeof(inst)) == 1
        first = inst.loops[0]
        return dict(library=lib.sf_version_string().decode(), frames=info.frames, channels=info.channels,
                    rate=info.rate, root=inst.note, nloops=inst.nloops, mode=first.mode, count=first.count,
                    start=first.start, end_as_reported=first.end)
    finally:
        lib.sf_close(f)


def raw_nonsampler(path):
    blocks = []
    with path.open("rb") as f:
        assert f.read(4) == b"RIFF"
        size, magic = struct.unpack("<I4s",f.read(8))
        assert magic == b"WAVE" and size+8 == path.stat().st_size
        while raw_header := f.read(8):
            kind, count = struct.unpack("<4sI", raw_header)
            raw = raw_header + f.read(count + count%2)
            assert len(raw) == 8+count+count%2
            if kind != b"smpl":
                blocks.append((kind.decode("ascii"), raw))
    return blocks


def main():
    base = FIXTURES / "flute.wav"
    edited = FIXTURES / "instrument.wav"
    audition = FIXTURES / "audition.wav"
    measure = inspect_sampler(edited)
    assert (measure["root"],measure["start"],measure["end_as_reported"],measure["mode"],
            measure["count"],measure["nloops"]) == (69,22050,43103,801,0,1), measure
    original = raw_nonsampler(base)
    assert original == raw_nonsampler(edited)
    with wave.open(str(base)) as source, wave.open(str(audition)) as preview:
        source.setpos(22050)
        block = source.readframes(21053)
        rendered = preview.readframes(preview.getnframes())
        assert rendered == 3 * block
    report = dict(third_party=measure,
                  raw_preserved=[dict(kind=kind, bytes_including_header_and_pad=len(raw),
                                      sha256=sha256(raw).hexdigest()) for kind,raw in original],
                  three_cycles_pcm_bytes=len(rendered), preview_pcm_sha256=sha256(rendered).hexdigest())
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
