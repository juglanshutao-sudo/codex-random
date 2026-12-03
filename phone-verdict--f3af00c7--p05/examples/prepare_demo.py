"""Rebuild the example annotations from a real, unmodified FSDD digit recording."""
from pathlib import Path
from dataclasses import replace
import sys
import wave
from fractions import Fraction
root = Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent))
from grid_io import Grid, Interval, Tier, decimal_text, quoted, write_grid

with wave.open(str(root/'6_jackson_0.wav')) as w:
    frames, rate = w.getnframes(), w.getframerate()
end = Fraction(frames,rate)
phones = ['', 's', 'ɪ', 'k', 's', '']

def intervals(times):
    return tuple(Interval(a,b,label) for a,b,label in zip(times,times[1:],phones))

# Reference picked from 10 ms spectral-energy traces; example annotation only.
edges = [Fraction(k,1000) for k in (0,150,320,460,560,775)] + [end]
r = intervals(edges)
long = ['File type = "ooTextFile"','Object class = "TextGrid"', '',
        'xmin = 0',f'xmax = {decimal_text(end)}','tiers? <exists>', 'size = 1',
        'item []:','    item [1]:','        class = "IntervalTier"','        name = "phones"',
        '        xmin = 0',f'        xmax = {decimal_text(end)}',f'        intervals: size = {len(r)}']
for i,phone in enumerate(r,1):
    long += [f'        intervals [{i}]:',f'            xmin = {decimal_text(phone.start)}',
             f'            xmax = {decimal_text(phone.end)}',f'            text = {quoted(phone.label)}']
(root/'reference.TextGrid').write_text('\n'.join(long)+'\n',encoding='utf-8')
# Duration-only baseline takes a pronunciation and allocates equal numbers of samples.
edges = [Fraction(round(i*frames/len(phones)),rate) for i in range(len(phones)+1)]
ct = Tier('IntervalTier','phones',Fraction(0),end,intervals(edges))
write_grid(Grid(Fraction(0),end,(ct,)),root/'candidate.TextGrid')
# Variant changes a single raw transcription convention and preserves all times.
arpa = replace(ct, items=tuple(replace(p,label='IH') if p.label=='ɪ' else p for p in ct.items))
write_grid(Grid(Fraction(0),end,(arpa,)),root/'candidate-arpa.TextGrid')
