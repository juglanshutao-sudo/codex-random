"""Compare hand-calculated layout intervals with a real receiver and measured WAV notes."""
from array import array
import csv
import math
from pathlib import Path
import sys
import wave
from receiver import receive

ROOT = Path(__file__).resolve().parents[1]
KEYS = [57,60,61,62,65,67,64,57]
# Written from a pitch ladder continuing ... -670,-470,0,100,300,770,870,1070,...
EXPECTED = {
    2: [-470,0,100,None,770,870,300,-470],
    3: [-670,0,100,None,870,1070,770,-670],
}


def estimate(samples, rate):
    times = []
    for i,(a,b) in enumerate(zip(samples,samples[1:])):
        if a <= 0 < b:
            times.append(i-a/(b-a))
    if len(times) < 12:
        raise ValueError("too few rising zero crossings")
    return rate*(len(times)-1)/(times[-1]-times[0])


def main():
    out = csv.writer(sys.stdout,lineterminator="\n")
    out.writerow(("stride","beat","key","expected_cents","receiver_cents","wav_cents","window_peak"))
    for stride,expected in EXPECTED.items():
        folder = ROOT/"demo"/f"stride{stride}"
        synth = receive((folder/"tuning.syx").read_bytes(),stride)
        with wave.open(str(folder/"stair.wav")) as w:
            rate = w.getframerate()
            pcm = array("h",w.readframes(w.getnframes()))
        if sys.byteorder != "little":
            pcm.byteswap()
        for beat,(key,cents) in enumerate(zip(KEYS,expected)):
            a,b = (round((beat*.6+offset)*rate) for offset in (.14,.37))
            segment = pcm[a:b]
            peak = max(map(abs,segment))
            if cents is None:
                assert not peak and synth[key] == key*100
                out.writerow((stride,beat,key,"hole","unchanged","silent",peak))
                continue
            received = synth[key]-5700  # 220 Hz corresponds to MIDI 57 in 12edo.
            measured = 1200*math.log2(estimate(segment,rate)/220)
            assert abs(received-cents) <= 50/16384 + 1e-8
            assert abs(measured-cents) < .05
            out.writerow((stride,beat,key,cents,f"{received:.6f}",f"{measured:.6f}",peak))


if __name__ == "__main__":
    main()
