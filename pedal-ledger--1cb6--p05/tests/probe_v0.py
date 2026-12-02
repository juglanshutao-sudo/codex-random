"""Can note-release and pedal evidence cross tracks and a tempo change?"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from smf import parse
from examples.make_demo import make_midi

sample = make_midi([
    [(480, "ff51030f4240"), (960, "ff2f00")],
    [(0, "903c50"), (240, "803c20"), (240, "ff2f00")],
    [(100, "b04040"), (720, "403f"), (960, "ff2f00")],
])
_, ppqn, _, events = parse(sample)
held = pedal = False
current_tempo = 500_000
clock = previous = 0
for e in events:
    clock += (e.tick - previous) * current_tempo
    previous = e.tick
    if e.kind == "tempo":
        current_tempo = e.data[0]
    if e.kind == "on":
        held = True
    if e.kind == "off":
        assert held and pedal
        held = False
        key_ms = clock / ppqn / 1000
    if e.kind == "cc":
        pedal = e.data[1] >= 64
        if not pedal:
            sound_ms = clock / ppqn / 1000
            end_ref = e.ref
assert (key_ms, sound_ms, end_ref) == (250, 1000, "T3E2")
print(f"PPQN={ppqn} physical={key_ms:g}ms sounding={sound_ms:g}ms end={end_ref} PASS")
