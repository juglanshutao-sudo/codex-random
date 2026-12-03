"""Check the corrected solo-part instructions against the actual chart and PDFs."""
import csv
import re
import subprocess
from pathlib import Path
from score import ROOT, RATE, SLUGS, read_score, start_frame

def verify():
    bars=read_score()
    rows=[]
    for lane,name in enumerate(SLUGS):
        pdf=next((ROOT/'scores').glob('*-'+name+'.pdf'))
        raw=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True)
        flat=re.sub(r'\s+', '', raw)
        rests=sum(not any(h.lane==lane for h in bar) for bar in bars)
        assert flat.count('整小节休止')==rests, (name,rests)
        for index in range(1,len(bars)):
            hits=[h for h in bars[index] if h.lane==lane]
            if hits and not any(h.lane==lane for h in bars[index-1]):
                first=hits[0]
                time=first.frame/RATE
                stamp=f'{int(time)//60}:{time%60:06.3f}'
                assert stamp in flat, (name,stamp)
                rows.append([name,index+1,first.tick,first.frame,stamp,len(hits)])
    counts=[sum(h.lane==0 for h in bar) for bar in bars[8:16]]
    assert counts==[0,3,5,5,2,0,0,3]
    assert ['scissors',10,15,693000,'0:28.875',3] in rows
    assert ['scissors',16,3,1062000,'0:44.250',3] in rows
    with (ROOT/'evidence/v2/reentries.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow(['part','bar','first_tick','frame','clock','hits_in_bar'])
        w.writerows(rows)
    print('m9–16 scissors',counts,'; exact marked entries',len(rows))
if __name__=='__main__':
    verify()
