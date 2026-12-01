"""Compare elapsed note event times against Mido's SMF playback iterator."""
from fractions import Fraction
from pathlib import Path

import mido
from tempo import parse


def main():
    path = Path(__file__).with_name("examples") / "cue.mid"
    model = parse(path.read_bytes())
    midi = mido.MidiFile(path)
    tick = 0
    note_ticks = []
    for event in midi.tracks[1]:
        tick += event.time
        if event.type == "note_on":
            note_ticks.append(tick)
    clock = 0.0
    note_us = []
    for event in midi:
        clock += event.time
        if event.type == "note_on":
            note_us.append(clock * 1e6)
    assert len(note_ticks) == len(note_us) == 10
    print(f"Mido {mido.version_info}, cue.mid, merged MIDI playback")
    print("tick\texact_us\tmido_us\tabs_error_us")
    maximum = Fraction(0)
    for tick, measured in zip(note_ticks, note_us):
        exact = model.time_at(tick)
        error = abs(exact - Fraction(measured))
        maximum = max(maximum, error)
        print(f"{tick}\t{exact}\t{measured:.9f}\t{float(error):.3e}")
    assert maximum < Fraction(1, 1000000)
    print(f"10 note event times checked; maximum absolute error {float(maximum):.3e} us")


if __name__ == "__main__":
    main()
