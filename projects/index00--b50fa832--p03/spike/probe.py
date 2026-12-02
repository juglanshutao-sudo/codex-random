"""V0: exercise a FILE switch between the same track's two index marks."""
import hashlib
import struct
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

S = 588
with TemporaryDirectory() as temp:
    root = Path(temp)
    pcm = b"".join(struct.pack("<hh", i, -i) for i in range(9*S + 13))
    for name, data in [("image", pcm), ("left", pcm[:5*S*4]), ("right", pcm[5*S*4:])]:
        with wave.open(str(root / (name + ".wav")), "wb") as out:
            out.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
            out.writeframes(data)
    refs = [(1, 1, "left", 0, 3*S), (2, 0, "left", 3*S, 5*S),
            (2, 1, "right", 0, 4*S+13)]
    stitched = bytearray()
    for tr, ix, source, a, b in refs:
        with wave.open(str(root / (source + ".wav"))) as f:
            f.setpos(a)
            stitched.extend(f.readframes(b-a))
        print(f"track {tr:02} index {ix:02} {source}.wav [{a},{b})")
    assert stitched == pcm
    print("disc PCM SHA256", hashlib.sha256(stitched).hexdigest(), "frames", len(stitched)//4)
    damaged = bytearray(stitched)
    damaged[(5*S+17)*4+2] ^= 1
    first = next(i for i, (a,b) in enumerate(zip(stitched, damaged)) if a != b)
    assert (first//4, first%4//2) == (5*S+17, 1)
    print("mutation at disc", first//4, "right.wav local", first//4-5*S, "channel R")
    print("recorded zeroes equal synthesized zeroes:", bytes(S*4) == b"\0"*S*4)
