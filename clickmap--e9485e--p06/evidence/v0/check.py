from fractions import Fraction
import wave
from array import array
with wave.open('probe.wav','rb') as f:
    frames = f.getnframes()
    rate = f.getframerate()
    samples = array('h',f.readframes(frames))
wav = [i for i,n in enumerate(samples) if n]
midi = [Fraction(x.strip()) for x in open('midi.times')]
assert len(wav)==len(midi)==22
errors = [abs(s-t*rate) for s,t in zip(wav,midi)]
assert max(errors)<=Fraction(1,2)
assert midi[4] == 2 and midi[8] == 4
ideal = 4+7*60/133
drift = abs(frames/rate - ideal)
assert drift < 1/48000
print(f'22 decoded notes, WAV frames {frames}, section B at sample {wav[8]}, max offset {float(max(errors)):.6f} samples, end differs from ideal quarter BPM by {drift*1e6:.3f} us.')
