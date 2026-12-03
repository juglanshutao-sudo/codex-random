"""Original procedural guide and performer sheets, both driven by the accepted take."""
import csv
import hashlib
import textwrap
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

RATE=22050


def sec(ms):
    return f'{ms/1000:.3f}'.rstrip('0').rstrip('.') or '0'


def make_wave(voice, length, rng):
    n=max(1,int(round(length*RATE)))
    t=np.arange(n)/RATE
    def noise(lo,hi):
        return sosfilt(butter(2,(lo,hi),btype='bandpass',fs=RATE,output='sos'), rng.normal(0,1,n))
    def modes(freqs,amp,decays):
        return sum(a*np.sin(2*np.pi*f*t)*np.exp(-t/d) for f,a,d in zip(freqs,amp,decays))
    if voice=='knock':
        y=modes((94,171,338,723),(.81,.52,.30,.10),(.045,.055,.032,.018))+.39*noise(85,1700)*np.exp(-t/.019)
    elif voice=='bell':
        y=modes((715,1138,1924,2759,3983),(.62,.34,.17,.13,.07),(.41,.31,.24,.18,.13))+.24*noise(1200,7500)*np.exp(-t/.009)
    elif voice=='comb':
        y=np.zeros(n)
        grain=np.arange(int(.084*RATE))/RATE
        for strike in np.linspace(0,min(length*.74,.36),19)**1.12:
            i=int(strike*RATE)
            f=540+690*min(1,strike/.32)
            z=(np.sin(2*np.pi*f*grain)+.32*np.sin(2*np.pi*2.43*f*grain))*np.exp(-grain/.016)
            use=min(len(z),n-i)
            if use>0:
                y[i:i+use]+=z[:use]*(.5+rng.uniform(0,.35))
    elif voice=='rice':
        y=np.zeros(n)
        span=min(.68,length*.83)
        for strike in rng.beta(1.5,2.5,90)*span:
            i=int(strike*RATE)
            m=min(n-i,int(.026*RATE))
            if m<=0:
                continue
            tt=np.arange(m)/RATE
            hz=rng.uniform(970,4000)
            y[i:i+m]+=rng.uniform(.15,1)*np.exp(-tt/.0035)*(np.sin(2*np.pi*hz*tt)+.7*rng.normal(0,1,m))
        y+=.20*noise(420,4200)*np.sin(np.pi*np.minimum(t/span,1))**2
    elif voice=='paper':
        span=min(.45,length*.92)
        env=np.sin(np.pi*np.minimum(t/span,1))**1.4
        snap=sum(np.exp(-np.abs(t-d)/rng.uniform(.002,.011)) for d in rng.uniform(.001,span,15))
        y=noise(620,7100)*(env*.24+snap*1.3)
    else:
        span=min(.49,length*.94)
        y=(noise(230,2800)+.35*noise(1300,6100))*np.sin(np.pi*np.minimum(t/span,1))**1.8
    y*=np.minimum(t/.002,1)*np.minimum(np.maximum(0,length-t)/.012,1)
    # A soft limiter preserves the tails of the resonances.
    return np.tanh(y/(np.quantile(np.abs(y),.99)+.12))


def render_audio(score,rows,dest):
    mix=np.zeros((int(score['length']*RATE/1000),2))
    cues={c['id']:c for c in score['cues']}
    for r in rows:
        c=cues[r['id']]
        p=score['props'][r['prop']]
        seed=int.from_bytes(hashlib.sha256(c['id'].encode()).digest()[:8],'big')
        rng=np.random.default_rng(seed)
        pan=[.30,.50,.70][p['x']]
        stereo=np.sqrt([1-pan,pan])
        for index,offset in enumerate(c['strokes']):
            # A strike can ring across the next strike but is damped when the gesture stops.
            length=min((c['duration']-offset)/1000, {'bell':1.7,'knock':.38,'rice':.81,'comb':.50,'paper':.48,'cloth':.52}[p['voice']])
            y=make_wave(p['voice'],length,rng)
            start=round((r['hit']+offset)*RATE/1000)
            n=min(len(y),len(mix)-start)
            weight=1-.13*index/max(1,len(c['strokes'])-1)
            mix[start:start+n]+=c['gain']*weight*y[:n,None]*stereo
    scale=.87/max(.87,float(np.max(np.abs(mix))))
    with wave.open(str(dest),'wb') as out:
        out.setparams((2,2,RATE,0,'NONE','not compressed'))
        out.writeframes(np.round(mix*scale*32767).astype('<i2').tobytes())


INK='#18382f'
SECOND='#42584c'
WASH='#e7eee8'
GOLD='#b65a2c'


def render_pdf(score,rows,dest):
    pdf=Canvas(str(dest),pagesize=A4,invariant=True)
    pdf.setTitle(score['title']+' | performance score')
    w,h=A4
    def label(x,y,content,size=10,font='Helvetica',color=INK):
        pdf.setFillColor(HexColor(color))
        pdf.setFont(font,size)
        pdf.drawString(x,y,content)
    def rule(y):
        pdf.setStrokeColor(HexColor('#bac9bf'))
        pdf.line(32,y,w-32,y)
    def fit(x,y,txt,width,size=10,minimum=7,font='Helvetica',color=INK):
        while size>minimum and pdf.stringWidth(txt,font,size)>width:
            size-=.25
        if pdf.stringWidth(txt,font,size)>width:
            while len(txt)>1 and pdf.stringWidth(txt+'...',font,size)>width:
                txt=txt[:-1]
            txt+='...'
        label(x,y,txt,size,font,color)
    def heading(tag,title,subtitle):
        label(32,800,tag,9,'Helvetica-Bold',GOLD)
        fit(31,758,title,533,34,18,'Times-Bold')
        fit(33,733,subtitle,530,12,9,'Times-Italic',SECOND)
    def foot(text):
        rule(35)
        fit(33,20,text,530,8,7,'Helvetica',SECOND)
        pdf.showPage()
    cues={c['id']:c for c in score['cues']}
    pages=(len(rows)+17)//18
    for page in range(pages):
        heading('PERFORMANCE SCORE    /    ONE PLAYER',score['title'],score['subtitle'])
        label(33,703,'Watch in seconds. Take the prop at TAKE. Begin the sound at HIT. Dampen at STOP and park by FREE.',9)
        for x,t in zip([33,76,119,162,207,245,362],['TAKE','HIT','STOP','FREE','HAND','STATION / CUE','GESTURE / STROKE OFFSETS (s)']):
            label(x,677,t,8,'Helvetica-Bold',SECOND)
        for j,r in enumerate(rows[18*page:18*(page+1)]):
            y=653-j*32.5
            c=cues[r['id']]
            p=score['props'][r['prop']]
            if j%2==0:
                pdf.setFillColor(HexColor(WASH))
                pdf.roundRect(28,y-13,w-56,30,2,fill=1,stroke=0)
            for x,key in zip([33,76,119,162],['take','hit','stop','free']):
                label(x,y,sec(r[key]),10,'Courier-Bold' if key=='hit' else 'Courier')
            label(208,y,r['hand'],10,'Helvetica-Bold',GOLD)
            fit(245,y,p['station']+'  '+p['short'],108,10,8,'Helvetica-Bold')
            fit(245,y-10,c['id']+'   '+c['name'],110,8,7,'Helvetica',SECOND)
            fit(362,y,c['action'],200,10,7)
            offsets='  /  '.join(sec(v) for v in c['strokes'])
            fit(362,y-10,offsets,200,8,7,'Courier',SECOND)
        label(32,60,'LR = both hands.  A-F = marked stations on the bench plan.  Between cues keep the props silent.',9)
        foot(f'PERFORMER COPY     /     {sec(score["length"])} SECONDS     /     CUE SHEET {page+1} OF {pages}')
    heading('BENCH PLAN    /    SET BEFORE PLAYING', 'The night desk', 'View from your seat. Place everything within a relaxed reach of either hand.')
    for i,line in enumerate(textwrap.wrap(score['story'],96)[:3]):
        label(33,699-i*15,line,11,'Times-Roman')
    label(33,645,'FAR EDGE',8,'Helvetica-Bold',SECOND)
    for p in score['props'].values():
        x=32+178*p['x']; y=516+64*p['y']
        pdf.setFillColor(HexColor(WASH)); pdf.roundRect(x,y,167,56,4,stroke=0,fill=1)
        label(x+10,y+18,p['station'],26,'Times-Bold',GOLD)
        fit(x+42,y+23,p['short'],118,12,8,'Helvetica-Bold')
    label(33,498,'SEATED PLAYER  /  NEAR EDGE',8,'Helvetica-Bold',SECOND)
    for j,p in enumerate(score['props'].values()):
        y=466-j*36
        fit(33,y,p['station']+'  '+p['name'],160,10,8,'Helvetica-Bold')
        for k,line in enumerate(textwrap.wrap(p['note'],68)[:2]):
            label(206,y-k*11,line,9)
    rule(245)
    label(33,226,'SCENE LANDMARKS',9,'Helvetica-Bold',GOLD)
    for j,s in enumerate(score['sections'][:6]):
        y=202-j*20
        label(33,y,sec(s['start'])+' s',10,'Courier')
        fit(85,y,s['name'],112,10,8,'Helvetica-Bold')
        fit(206,y,s['direction'],355,10,8)
    label(33,71,'The WAV is a synthesized timing guide. Test reach, pickup noise and balance with your own props.',9)
    foot('PERFORMER COPY     /     PROP ARRANGEMENT     /     KEEP THIS SHEET BESIDE THE SCORE')
    pdf.save()


def save_csv(rows,path):
    with open(path,'w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['id','hand','prop','take','hit','stop','free'])
        writer.writeheader()
        writer.writerows(rows)
