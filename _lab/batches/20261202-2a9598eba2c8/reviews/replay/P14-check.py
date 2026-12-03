import csv,json,math,subprocess
from pathlib import Path
import numpy as np
for folder in [Path('media'),Path('/tmp/replay-second/take7'),Path('/tmp/replay-second/edited')]:
 meta=json.loads((folder/'render.json').read_text());T=meta['period']
 ev=list(csv.DictReader((folder/'events.csv').open()))
 k0=[e for e in ev if (e['role'],e['cycle'],e['chapter'],e['layer'])==('pulse','1','1','0')]
 times=[float(e['second']) for e in k0]
 cmd=['ffmpeg','-v','error','-i',str(folder/'undertow-master.flac'),'-f','s16le','-']
 y=np.frombuffer(subprocess.check_output(cmd),'<i2').reshape(-1,2)
 # One second of recorded coda after a further 1.05 s decay of the preceding percussion.
 begin=round((9*T+1.05)*48000); clip=y[begin:begin+48000].mean(axis=1)
 spec=abs(np.fft.rfft(clip*np.hanning(len(clip)),n=480000))
 peak=(1300+np.argmax(spec[1300:1651]))/10
 cmd[4]=str(folder/'crosscurrent-loop.flac');loop=np.frombuffer(subprocess.check_output(cmd),'<i2').reshape(-1,2).astype('i4')
 print(folder,len(y),len(loop),np.max(abs(loop[0]-loop[-1])),round(times[1]-times[0],4),round(times[-1]-times[-2],4),peak)
 if folder.name=='edited':
    r=[float(e['beat'])%8 for e in ev if (e['role'],e['cycle'],e['chapter'],e['layer'])==('answer','1','3','0')]
    print('chapter 3 answer offsets',sorted(set(r)))
