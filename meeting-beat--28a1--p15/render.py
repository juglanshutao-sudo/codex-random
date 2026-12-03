"""PCM instruments, playable MIDI and an annotated time ruler for the event score."""
import math
import os
import struct
import wave
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PAPER = '#faf6ec'
INK = '#163335'
PALETTE = ['#116b69','#a64922','#654681','#385b9e','#81445b']


def pcm(path, data, rate):
    with wave.open(str(path), 'wb') as f:
        f.setparams((1 if data.ndim==1 else data.shape[1],2,rate,0,'NONE','not compressed'))
        f.writeframes(data.astype('<i2').tobytes())


def instrument(kind, pitch, n, rate):
    if n < 2:
        raise ValueError('音符过短，无法在当前采样率演奏')
    t = np.arange(n) / rate
    frequency = 440 * 2**((pitch-69)/12)
    partials = {'wood':[(1,1,3.0),(2.01,.39,8.5),(3.91,.18,18)],
                'reed':[(1,.81,.5),(3,.37,.9),(5,.14,1.9),(7,.05,3.0)],
                'glass':[(1,.8,2.4),(2.73,.37,6.0),(4.06,.21,8.7)]}[kind]
    tone = np.zeros(n)
    for harmonic,strength,decay in partials:
        if frequency*harmonic < rate/2:
            tone += strength*np.exp(-decay*t)*np.sin(2*np.pi*frequency*harmonic*t+.38)
    attack = {'wood':.0025,'reed':.010,'glass':.0035}[kind]
    envelope = np.minimum(1, .018+t/attack) * np.minimum(1, (n-np.arange(n))/(rate*.021))
    return tone * envelope * .18


def variable(n):
    result = bytearray([n&127])
    while n > 127:
        n >>= 7
        result.insert(0, 128|(n&127))
    return bytes(result)


def midi_file(score, events, path):
    # One absolute-time grid, independent event times for voices with different tempos.
    ppq = 960
    def chunk(block):
        return b'MTrk' + struct.pack('>I',len(block)) + block
    tracks = [chunk(bytes.fromhex('00 ff 51 03 07 a1 20 00 ff 2f 00'))]
    notes = {n['id']:n for n in score['theme']}
    for ch,v in enumerate(score['voices']):
        # Skip General MIDI's drum channel. Reuse across tracks only for very large ensembles.
        ch = [0,1,2,3,4,5,6,7,8,10,11,12,13,14,15][ch%15]
        program = {'wood':12,'reed':71,'glass':10}[v['instrument']]
        timeline = [(0,0,bytes([0xc0+ch,program])),(0,1,bytes([0xb0+ch,10,round((v['pan']+1)*63.5)]))]
        for e in events:
            if e['voice']!=v['id']:
                continue
            start = round(F(e['on_s'])*2*ppq)
            end = max(start+1, round(F(e['off_s'])*2*ppq))
            velocity = round(105*notes[e['note']]['accent'])
            timeline.extend([(start,3,bytes([0x90+ch,e['midi'],velocity])),(end,2,bytes([0x80+ch,e['midi'],0]))])
        block = bytearray()
        last = 0
        for tick,_,msg in sorted(timeline):
            block += variable(tick-last) + msg
            last = tick
        tracks.append(chunk(block+b'\x00\xff\x2f\x00'))
    path.write_bytes(b'MThd'+struct.pack('>IHHH',6,1,len(tracks),ppq)+b''.join(tracks))


def timeline(score, scenario, events, out):
    fonts = [os.getenv('CANON_FONT',''),'/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','/System/Library/Fonts/PingFang.ttc','C:/Windows/Fonts/msyh.ttc','DejaVuSans.ttf']
    def font(size):
        for f in fonts:
            if f:
                try:
                    return ImageFont.truetype(f,size)
                except OSError:
                    pass
        return ImageFont.load_default()
    voices = score['voices']
    w,h = 1400, 400+102*len(voices)
    img = Image.new('RGB',(w,h),PAPER)
    g = ImageDraw.Draw(img)
    def label(x,y,s,size,color=INK):
        g.text((x,y),s,font=font(size),fill=color,anchor='lt')
    g.rectangle((0,0,16,h),fill=INK)
    label(55,38,'三线相会   /   速度卡农演奏谱',25)
    label(55,97,score['title']+' · '+scenario['title'],53)
    label(57,188,'横轴读秒；色块左端是起音，长度是时值，上下起伏是各自旋律音高。黑线标出指定会合。',23)
    l,r=236,w-92
    maxt=max(float(F(e['off_s'])) for e in events)
    def xpos(t):
        return l+(r-l)*float(t)/maxt
    baseline=288
    step=max(1,math.ceil(maxt/12))
    for s in range(0,math.ceil(maxt)+1,step):
        if s>maxt:
            continue
        x=xpos(s)
        g.line((x,baseline-6,x,baseline+len(voices)*102-14),fill='#dcd7cb',width=1)
        label(x-4,baseline-36,str(s),19)
    label(r+18,baseline-35,'秒',19)
    lookup={(e['voice'],e['note']):e for e in events}
    for i,v in enumerate(voices):
        y=baseline+102*i+34
        color=PALETTE[i%len(PALETTE)]
        label(54,y-17,v['id']+'  '+v['name'],24,color)
        label(55,y+18,v['instrument'].upper(),14,color)
        g.line((l,y+25,r,y+25), fill='#dcd7cb',width=1)
        for n in score['theme']:
            e=lookup[v['id'],n['id']]
            x=xpos(F(e['on_s']))
            end=xpos(F(e['off_s']))
            yp=y+10-(n['midi']-60)*2
            g.rounded_rectangle((x,yp-4,max(x+1,end),yp+4),radius=3,fill=color)
            g.line((x,yp-8,x,yp+7),fill=color,width=2)
    unique = {}
    for m in scenario['meetings']:
        e=lookup[m['voices'][0],m['note']]
        s=F(e['on_s'] if m['edge']=='attack' else e['off_s'])
        key=(s,m['note'],m['edge'])
        unique.setdefault(key,set()).update(m['voices'])
    for (s,n,edge),ids in unique.items():
        x=xpos(s)
        ys=[baseline+102*i+34 for i,v in enumerate(voices) if v['id'] in ids]
        y0,y1=min(ys)-26,max(ys)+42
        g.line((x,y0,x,y1),fill=INK,width=2)
        text=n+(' 起音' if edge=='attack' else ' 收音')+'  /  '+str(s)+' s'
        label(max(l,min(x-18,r-125)),y1+13,text,18)
    g.line((54,h-74,w-54,h-74),fill='#b2b3a9',width=2)
    label(55,h-48,'主题索引自 n00 起，拍位自 0 起    ·    按 events.csv 可还原每个音的绝对采样位置',18)
    img.save(out)


def render(score, scenario, events, out):
    rate = score['sample_rate']
    frames = max(e['off_sample'] for e in events) + rate//5
    mix = np.zeros((frames,2))
    notes = {n['id']:n for n in score['theme']}
    for v in score['voices']:
        mono = np.zeros(frames)
        for e in events:
            if e['voice']!=v['id']:
                continue
            start,end=e['on_sample'],e['off_sample']
            mono[start:end] += notes[e['note']]['accent'] * instrument(v['instrument'],e['midi'],end-start,rate)
        samples=np.rint(32767*mono).astype(np.int16)
        pcm(out/(v['id']+'.wav'),samples,rate)
        angle = (v['pan']+1)*np.pi/4
        mix += samples[:,None] * np.array([np.cos(angle),np.sin(angle)])
    if np.abs(mix).max() >= 32767:
        raise ValueError('声部叠加超出 PCM 范围')
    pcm(out/'mix.wav',np.rint(mix),rate)
    midi_file(score,events,out/'performance.mid')
    timeline(score,scenario,events,out/'ruler.png')
