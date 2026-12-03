"""Separate sounding and fingering parts, preserving the physical string in both."""
from array import array
import math
import sys
import wave
from xml.etree import ElementTree as ET

from engine import NAMES, ROMAN, spell

DURATIONS = {.25:('16th',False), .5:('eighth',False), .75:('eighth',True), 1:('quarter',False),
             1.5:('quarter',True), 2:('half',False), 3:('half',True), 4:('whole',False)}
RATE = 16000


def element(parent, tag, text=None, **attrs):
    e = ET.SubElement(parent,tag,attrs)
    if text is not None:
        e.text=str(text)
    return e


def write_xml(score, setup, kind, path):
    root=ET.Element('score-partwise',version='4.0')
    element(element(root,'work'),'work-title',score['title'])
    parts=element(root,'part-list')
    partname = setup['name']+(' · 指法记谱' if kind=='written' else ' · 实音')
    element(element(parts,'score-part',id='P1'),'part-name',partname)
    part=element(root,'part',id='P1')
    elapsed=0
    starts=[]
    for e in setup['path']:
        starts.append(elapsed)
        elapsed+=e['beats']
    metered = elapsed % 4 == 0 and all((start%4)+ev['beats']<=4 for start,ev in zip(starts,setup['path']))
    count=0
    for i,(start,event) in enumerate(zip(starts,setup['path'])):
        if i==0 or (metered and start%4==0):
            count+=1
            m=element(part,'measure',number=str(count))
        if i==0:
            a=element(m,'attributes')
            element(a,'divisions',4)
            ts=element(a,'time')
            if metered:
                element(ts,'beats',4)
                element(ts,'beat-type',4)
            else:
                element(ts,'senza-misura')
            clef=element(a,'clef')
            element(clef,'sign','G')
            element(clef,'line',2)
            d=element(m,'direction',placement='above')
            text='IV–I '+ ' / '.join(spell(n) for n in setup['strings'])+' · '+('按常规空弦读谱' if kind=='written' else '实音')
            element(element(d,'direction-type'),'words', text)
            element(d,'sound',tempo=str(score['tempo']))
        for j,n in enumerate(event['notes'] or [None]):
            note=element(m,'note')
            if j:
                element(note,'chord')
            if n is None:
                element(note,'rest')
            else:
                value=n[kind]
                if value//12-1 not in range(10):
                    raise ValueError(f"事件 {event['event']} 的 {spell(value)} 超出 MusicXML 记谱八度 0–9")
                p=element(note,'pitch')
                chroma=NAMES[value%12]
                element(p,'step',chroma[0])
                if len(chroma)>1:
                    element(p,'alter',1)
                element(p,'octave',value//12-1)
            element(note,'duration',round(4*event['beats']))
            ty,dot=DURATIONS[event['beats']]
            element(note,'type',ty)
            if dot:
                element(note,'dot')
            if n is not None:
                ns=element(note,'notations')
                te=element(ns,'technical')
                element(te,'fingering',n['finger'])
                element(te,'string',n['string'])
                if len(event['notes'])>=3:
                    element(ns,'arpeggiate',direction='up')
    ET.indent(root)
    ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)


def write_wav(score, setup, path):
    """Deterministic bowed-like synthesis. Frequency equals the sounding pitch."""
    beat=60/score['tempo']
    total=round(sum(e['beats'] for e in setup['path'])*beat*RATE)
    pcm=array('h')
    elapsed=0
    for e in setup['path']:
        start=round(elapsed*beat*RATE)
        elapsed+=e['beats']
        length=round(elapsed*beat*RATE)-start
        mix=[0.0]*length
        notes=sorted(e['notes'],key=lambda n:-n['string'])
        for j,n in enumerate(notes):
            delay=round(j*.025*RATE) if len(notes)>=3 else 0
            freq=440*2**((n['sound']-69)/12)
            harmonics=[(h,k) for h,k in enumerate((1,.31,.16+.024*n['string'],.08 if n['finger'] else .17),1)
                       if h*freq < RATE/2]
            for idx in range(delay,length):
                t=(idx-delay)/RATE
                env=min(1,t/.025,(length-idx-1)/(RATE*.075)) * (.79+.21*math.exp(-4*t))
                angle=2*math.pi*freq*t
                mix[idx]+=env*sum(k*math.sin(h*angle) for h,k in harmonics)
        gain=13000/max(1,len(notes))
        pcm.extend(round(v*gain) for v in mix)
    assert len(pcm)==total
    if sys.byteorder=='big':
        pcm.byteswap()
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,RATE,0,'NONE','not compressed'))
        out.writeframes(pcm.tobytes())
