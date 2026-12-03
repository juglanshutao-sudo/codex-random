"""Generate our own Artisan-shaped practice data; no third-party temperatures."""
import csv
import math
from pathlib import Path
HERE = Path(__file__).resolve().parent
def timer(t):
    return f'{t//60:02d}:{t%60:02d}'
def signal(phase,p):
    if phase==0:
        return 98+55*p+98*math.exp(-p*9)
    if phase==1:
        return 153.012094+43*p+2*math.sin(math.pi*p)
    return 196.012094+12*p
def create(letter,anchors,unit):
    events=['CHARGE','DRYe','FCs','DROP']
    labels=['CHARGE','DRY End','FCs','DROP']
    points=sorted(set(range(0,anchors[-1]+5,5))|set(anchors))
    with (HERE/f'{letter}.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,delimiter='\t')
        w.writerow(['Date:02.12.2026','Unit:'+unit]+[ev+':'+timer(t) for ev,t in zip(events,anchors)])
        w.writerow(['Time1','Time2','ET','BT','Event'])
        for t in points:
            if letter=='B' and 430<t<460:
                continue
            phase=min(2,max(0,sum(x<=t for x in anchors)-1))
            frac=(t-anchors[phase])/(anchors[phase+1]-anchors[phase])
            val=signal(phase,max(0,min(1,frac)))
            if letter=='B':
                val+=2.6*math.sin(math.pi*max(0,min(1,frac))) if phase==1 else 0
            if unit=='F':
                val=32+1.8*val
            reading='' if letter=='A' and t==125 else f'{val:.6f}'
            w.writerow([timer(t),timer(t-anchors[0]) if t>=anchors[0] else '',
                        '',reading,labels[anchors.index(t)] if t in anchors else ''])
if __name__=='__main__':
    create('A',[20,275,505,610],'C')
    create('B',[30,300,540,635],'F')
