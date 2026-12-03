"""Move a single identified aperture and render a controlled A/B comparison."""
import copy
import json
import math

import numpy as np
from scipy.io import wavfile

from engraving import INK, MUTED, FAINT, SERIF, circle, label, line, page, rect
from rotor import RATE, TICKS, centres, comparison_tone, insist, integer, period_ticks, validate

BEFORE = '#47617b'
AFTER = '#a34d34'


def moved_score(score, ring_id, movement):
    changed = copy.deepcopy(score)
    rings = {r['id']: r for r in changed['rings']}
    insist(ring_id in rings, f'找不到孔轨 {ring_id}')
    ring = rings[ring_id]
    group, hole, shift = movement
    g = integer(group, 1, ring['groups'], '组号（从 1 起）') - 1
    h = integer(hole, 1, len(ring['offsets']), '组内孔号（从 1 起）') - 1
    integer(shift, 1-TICKS, TICKS-1, '位移格数')
    insist(shift != 0, '位移须改变孔位')
    moves = {(a,b): delta for a,b,delta in ring.get('move', [])}
    nominal = g * (TICKS // ring['groups']) + ring['offsets'][h]
    original = (nominal + moves.get((g,h),0)) % TICKS
    target = (original + shift) % TICKS
    total = (target - nominal) % TICKS
    if total:
        moves[g,h] = total if total <= TICKS//2 else total - TICKS
    else:
        moves.pop((g,h),None)
    if moves:
        ring['move'] = [[a,b,d] for (a,b),d in sorted(moves.items())]
    else:
        ring.pop('move',None)
    validate(changed)
    why = dict(ring=ring_id,group=group,hole=hole,shift_ticks=shift,
               before_tick=original,after_tick=target,width_ticks=ring['width'])
    return changed, why


def position_plate(old, new, info, takes):
    """Full ring, unwrapped detail and phase-aligned decoded PCM on the same angular axis."""
    why = info['change']
    orig, delta, width = why['before_tick'], why['shift_ticks'], why['width_ticks']
    distance = max(6, 1.8*width)
    lo = min(orig,orig + delta) - distance
    hi = max(orig,orig + delta) + distance
    left,right = 455,1039
    def xpos(tick):
        return left + (tick - lo) / (hi - lo) * (right-left)
    def dial(tick, radius):
        a = 2 * math.pi * tick / TICKS
        return 218 + radius * math.sin(a), 326 - radius * math.cos(a)
    p = page(778,'单孔对位 · ' + old['name'])
    p += [label(44,42,'SEEBECK  /  SINGLE APERTURE',14,letter_spacing=2),
          label(1055,42,'PLATE   03',14,text_anchor='end'), line(44,60,1055,60,INK),
          label(44,111,'单孔对位',37,font_family=SERIF),
          label(1055,104,f"{why['ring']}　 /　 第 {why['group']} 组 · 第 {why['hole']} 孔",19,text_anchor='end'),
          label(44,148,f"{old['name']}　／　顺时针从顶端数格",16,MUTED),
          label(left,148,'孔位展开',20,font_family=SERIF)]
    p += [circle(218,326,132,'none',FAINT), circle(218,326,2,INK)]
    for tick in range(0,720,30):
        p.append(line(*dial(tick,140),*dial(tick,146 if tick%180 else 152),MUTED))
    for tick in centres(old):
        p.append(circle(*dial(tick,132),3.2,BEFORE))
    for tick,r,color in [(orig,126,BEFORE),(orig+delta,138,AFTER)]:
        p.append(line(*dial(tick,102),*dial(tick,157),color,2))
        p.append(circle(*dial(tick,r),4,color))
    p += [label(218,164,'0°',12,MUTED,text_anchor='middle'), label(218,505,'每格 0.5°　／　每圈 720 格',14,MUTED,text_anchor='middle')]
    # A and B occupy separate rows, so nearly coincident aperture edges stay visible.
    for tag,ring,target,y,color in [('A',old,orig,220,BEFORE),('B',new,orig+delta,292,AFTER)]:
        p += [label(left-29,y+5,tag,19,color),line(left,y,right,y)]
        for h in centres(ring):
            first=math.ceil((lo-width/2-h)/TICKS)
            last=math.floor((hi+width/2-h)/TICKS)
            for revolution in range(first,last+1):
                position=int(h)+revolution*TICKS
                l=max(lo,position-width/2); r=min(hi,position+width/2)
                if r<=l:
                    continue
                p.append(rect(xpos(l),y-8,xpos(r)-xpos(l),16,color if position==target else FAINT))
        x=xpos(target)
        p += [line(x,y-15,x,y+13,INK),label(x,y-21,f'{target % TICKS} 格',15,color,text_anchor='middle')]
    p += [label(left,342,f"位移 {delta:+d} 格（{delta*0.5:+g}°）　 单孔宽 {width:g} 格",18),
          label(left,373,f"每秒十转，孔心通过喷口的相对时间变化 {delta * 100/TICKS:+.3f} ms。",15,MUTED),
          label(left,416,'几何重复',14,MUTED),label(left+294,416,'解码最强谱峰',14,MUTED)]
    for i,(tag,color) in enumerate([('A',BEFORE),('B',AFTER)]):
        at=450 + i*37
        facts=info['takes'][tag]
        p.extend([label(left,at,f"{tag}　{facts['repeat_ms']:g} ms",21,color),
                  label(left+294,at,f"{facts['peak_hz']} Hz",21,color)])
    p += [line(44,530,1055,530,INK),label(44,569,'同相位声压',24,font_family=SERIF),
          label(1050,566,'来自试听 WAV · 纵轴共用同一振幅尺度',14,MUTED,text_anchor='end')]
    samples = np.arange(math.ceil(lo*RATE/(10*TICKS)), math.floor(hi*RATE/(10*TICKS))+1)
    ticks = samples * (10*TICKS) / RATE
    xs = 76+(ticks-lo)/(hi-lo)*950
    indexes = RATE//2 + samples
    amplitude = max(1, max(np.max(np.abs(take.astype(float))) for take in takes))
    # At most 8,000 input frames here. Retain real PCM vertices even on wide moves.
    for tag,take,color in zip(('A','B'),takes,(BEFORE,AFTER)):
        ys = 678 - take[indexes].astype(float)/amplitude * 87
        coords=' '.join(f'{x:.2f},{y:.2f}' for x,y in zip(xs,ys))
        dash = ' stroke-dasharray="5 3"' if tag=='B' else ''
        p.append(f'<polyline points="{coords}" stroke="{color}" stroke-width="2.1" fill="none"{dash}/>')
    p += [line(76,699,1026,699),label(76,721,f'{lo%TICKS:g} 格',13,MUTED),
          label(1026,721,f'{hi%TICKS:g} 格',13,MUTED,text_anchor='end'),
          line(44,743,1055,743,INK),label(45,767,'A  原位 · 实线',14,BEFORE),
          label(193,767,'B  改位 · 虚线',14,AFTER),label(1055,767,'PHASE   /   PRESSURE',12,MUTED,text_anchor='end')]
    return '\n'.join([*p,'</svg>'])


def write_pair(score, changed, why, directory):
    chosen = why['ring']
    old, new = [next(r for r in s['rings'] if r['id']==chosen) for s in (score,changed)]
    sounds = [comparison_tone(r) for r in (old,new)]
    # One gain preserves genuine differences. Do not normalize each take separately.
    reference = max(np.sqrt(np.mean(s[RATE//4:5*RATE//4]**2)) for s in sounds)
    gain = min(10**(-18/20)/reference, .89/max(np.max(np.abs(s)) for s in sounds))
    silence = np.zeros(RATE//2)
    playback = np.concatenate([part for s in sounds*2 for part in (s*gain,silence)])
    path=directory/'pair.wav'
    wavfile.write(path,RATE,np.rint(playback*32767).astype(np.int16))
    rate, wav = wavfile.read(path)
    takes = [wav[i*2*rate:i*2*rate+rate*3//2] for i in range(2)]
    conditions=dict(rps=10,phase_at_onset_turns=0,sample_rate=rate,
                    pressure_gain=gain,fade_seconds=.05,note_seconds=1.5,silence_seconds=.5,
                    sequence=['A','B','A','B'],mono=True)
    info=dict(format=1,change=why,conditions=conditions,takes={})
    for tag,ring,decoded in zip(('A','B'),(old,new),takes):
        stable=decoded[rate//4:rate*5//4].astype(float)/32768
        peaks=np.abs(np.fft.rfft(stable-stable.mean()))
        shift=period_ticks(ring)
        info['takes'][tag]=dict(holes=len(centres(ring)),repeat_ticks=shift,repeat_ms=100*shift/TICKS,
                                peak_hz=int(np.argmax(peaks[1:])+1),rms_dbfs=float(20*np.log10(np.sqrt(np.mean(stable**2)))))
    # Storing both native scores lets a player re-orchestrate either half.
    for name,data in [('before.json',score),('after.json',changed),('comparison.json',info)]:
        (directory/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (directory/'aperture.svg').write_text(position_plate(old,new,info,takes),encoding='utf-8')
