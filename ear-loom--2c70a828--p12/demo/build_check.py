"""Generate the 2 s left-then-right orientation cue using the Python standard library."""
import array
import math
from pathlib import Path
import sys
import wave

RATE=24000
data=array.array('h')
for i in range(2*RATE):
    t=i%RATE
    on=t<18000
    envelope=math.sin(math.pi/2*max(0,min(1,t/120,(17999-t)/120)))**2
    tone=round(6500*envelope*math.sin(2*math.pi*440*t/RATE)) if on else 0
    data.extend((tone,0) if i<RATE else (0,tone))
if sys.byteorder!='little':data.byteswap()
with wave.open(str(Path(__file__).with_name('headphone-check.wav')),'wb') as f:
    f.setparams((2,2,RATE,0,'NONE','not compressed'))
    f.writeframes(data.tobytes())
