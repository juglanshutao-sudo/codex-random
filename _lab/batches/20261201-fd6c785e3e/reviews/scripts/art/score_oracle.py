import collections,re,subprocess
import sys
from pathlib import Path
import numpy as np
root=Path(sys.argv[1]).resolve()
lines=[row for row in (root/'tune.txt').read_text().splitlines() if row.strip() and not row.startswith('#')]
T=22050; beat=60/96; length={'e':.5,'q':1,'dq':1.5,'h':2,'w':4}
freq=[0,2,4,5,7,9,11]
total=0
for i,name in enumerate(('treble','alto','tenor','bass')):
 raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(root/'demo'/f'{name}.mp3'),'-f','f32le','-ac','1','-ar',str(T),'pipe:1'])
 x=np.frombuffer(raw,'<f4'); at=4; errs=[]; onsethrs=[]
 for row in lines:
  col=row.split('|')[i]; begin=at
  for val,rhy in re.findall(r'(R|-?\d+)(dq|e|q|h|w)',col):
   beats=length[rhy]
   if val!='R':
    d=int(val)-1; octv,step=divmod(d,7); pitch=55+12*octv+freq[step]; exp=440*2**((pitch-69)/12)
    y=x[round((at+.075/beat)*beat*T):round((at+beats-.075/beat)*beat*T)]
    powers=abs(np.fft.rfft(y*np.hanning(len(y)),131072))
    measured=np.argmax(powers)*T/131072
    errs.append(1200*abs(np.log2(measured/exp)))
   at+=beats
  assert at-begin==4
 assert at==68
 print(name,len(errs),'attacks; worst cents',round(max(errs),3),'duration',len(x)/T)
 assert max(errs)<2
 total+=len(errs)
print('total',total)
