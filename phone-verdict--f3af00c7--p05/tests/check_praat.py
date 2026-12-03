"""Optional independent interoperability check; requires praat-parselmouth."""
from pathlib import Path
import parselmouth
from parselmouth.praat import call
root = Path(__file__).resolve().parents[1]/'examples'
sound = parselmouth.Sound(str(root/'6_jackson_0.wav'))
g = parselmouth.read(str(root/'review-demo'/'review.TextGrid'))
print('Parselmouth',parselmouth.VERSION,'Praat',parselmouth.PRAAT_VERSION)
assert abs(g.xmax-sound.xmax)<1e-12
assert call(g,'Get number of tiers') == 3
print('audio',sound.sampling_frequency,'Hz',sound.n_samples,'samples;',g.xmin,g.xmax)
for i in range(1,4):
    print(i,call(g,'Get tier name',i))
assert call(g,'Get number of points',3)==3
for k,expected in enumerate([.32,.46,.775],1):
    t = call(g,'Get time of point',3,k)
    assert abs(t-expected)<1e-12
    print(f'{t:.3f}',call(g,'Get label of point',3,k))
