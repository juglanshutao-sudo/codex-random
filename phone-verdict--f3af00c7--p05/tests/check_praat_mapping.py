"""Re-open the example exports with actual Praat, then compare to source tiers."""
from pathlib import Path
import parselmouth
from parselmouth.praat import call
root=Path(__file__).resolve().parents[1]/'examples'
r=parselmouth.read(str(root/'reference.TextGrid'))
c=parselmouth.read(str(root/'candidate-arpa.TextGrid'))
print('Praat',parselmouth.PRAAT_VERSION)
for mode,points in [('strict',2),('mapped',3)]:
    g=parselmouth.read(str(root/f'cross-alphabet-{mode}'/'review.TextGrid'))
    assert call(g,'Get number of points',3)==points
    for i,source in [(1,r),(2,c)]:
        for n in range(1,7):
            for command in ['Get label of interval','Get start time of interval','Get end time of interval']:
                assert call(source,command,1,n)==call(g,command,i,n)
    spans=[call(g,'Get time of point',3,k) for k in range(1,points+1)]
    print(mode,'original reference and candidate intervals identical to inputs.',
          f"Labels [3]: {call(g,'Get label of interval',1,3)} / {call(g,'Get label of interval',2,3)};",'points',spans)
