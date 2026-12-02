"""MusicXML 4.0 score-partwise output, preserving rests and sounded MIDI pitch."""
import statistics
from fractions import Fraction
import xml.etree.ElementTree as ET

def field(node, tag, value=None, **attrs):
    child = ET.SubElement(node, tag, attrs)
    if value is not None:
        child.text = str(value)
    return child

def rhythm(note, ticks, ppq):
    span = Fraction(ticks, ppq)
    types = [(Fraction(4,2**i), name) for i,name in enumerate(
        ('whole','half','quarter','eighth','16th','32nd','64th','128th','256th','512th','1024th'))]
    for dots, factor in enumerate((1, Fraction(3,2), Fraction(7,4))):
        for base,name in types:
            if base*factor == span:
                field(note,'type',name)
                for _ in range(dots):
                    field(note,'dot')
                return
    base,name = min(types,key=lambda t: abs(t[0]-span))
    field(note,'type',name)
    ratio=base/span
    modification=field(note,'time-modification')
    field(modification,'actual-notes',ratio.numerator)
    field(modification,'normal-notes',ratio.denominator)

def write_note(measure, pitch, ticks, ppq, tied_before, tied_after, transpose):
    note=field(measure,'note')
    if pitch is None:
        field(note,'rest')
    else:
        written=pitch-12*transpose
        pc=written%12
        node=field(note,'pitch')
        field(node,'step','CCDDEFFGGAAB'[pc])
        if pc in (1,3,6,8,10):
            field(node,'alter',1)
        field(node,'octave',written//12-1)
    field(note,'duration',ticks)
    ties=[]
    if pitch is not None:
        if tied_before:
            ties.append('stop')
        if tied_after:
            ties.append('start')
    for t in ties:
        field(note,'tie',type=t)
    rhythm(note,ticks,ppq)
    if ties:
        markings=field(note,'notations')
        for t in ties:
            field(markings,'tied',type=t)

def spans(notes,end):
    cursor=0
    for start,length,pitch,*_ in notes:
        if start>cursor:
            yield cursor,start,None
        cursor=start+length
        yield start,cursor,pitch
    if cursor<end:
        yield cursor,end,None

def musicxml(d,tracks,sections,end,ppq):
    score=ET.Element('score-partwise',{'version':'4.0'})
    field(field(score,'work'),'work-title',d['title'])
    names=field(score,'part-list')
    bar=4*ppq
    marks={}
    for tick,name in sections:
        marks.setdefault(tick//bar,[]).append((tick%bar,name))
    for index,(voice,notes) in enumerate(zip(d['voices'],tracks),1):
        pid=f'P{index}'
        ident=pid+'-I1'
        declaration=field(names,'score-part',id=pid)
        field(declaration,'part-name',voice['name'])
        field(field(declaration,'score-instrument',id=ident),'instrument-name',voice['name'])
        instrument=field(declaration,'midi-instrument',id=ident)
        field(instrument,'midi-channel',index)
        field(instrument,'midi-program',voice['program']+1)
        part=field(score,'part',id=pid)
        bass=statistics.median(n[2] for n in notes)<60
        transpose=0
        measures=[]
        for pos in range(0,end,bar):
            k=pos//bar
            m=field(part,'measure',number=str(k+1))
            if pos+bar>end:
                m.set('implicit','yes')
            if k==0:
                attr=field(m,'attributes')
                field(attr,'divisions',ppq)
                time=field(attr,'time')
                field(time,'beats',4)
                field(time,'beat-type',4)
                clef=field(attr,'clef')
                field(clef,'sign','F' if bass else 'G')
                field(clef,'line',4 if bass else 2)
            if index==1:
                for offset,name in marks.get(k,[]):
                    direction=field(m,'direction',placement='above')
                    field(field(direction,'direction-type'),'rehearsal',name)
                    if offset:
                        field(direction,'offset',offset)
                if k==0:
                    direction=field(m,'direction',placement='above')
                    metronome=field(field(direction,'direction-type'),'metronome')
                    field(metronome,'beat-unit','quarter')
                    field(metronome,'per-minute',d['tempo'])
                    field(direction,'sound',tempo=str(d['tempo']))
            measures.append(m)
        for start,stop,pitch in spans(notes,end):
            cursor=start
            while cursor<stop:
                k=cursor//bar
                boundary=min(stop,(k+1)*bar)
                # XML octaves are 0..9. Write sub-C0 notes an octave up for
                # the player and specify their concert transposition explicitly.
                if pitch is not None:
                    wanted=-1 if pitch<12 else 0
                    if transpose!=wanted:
                        trans=field(field(measures[k],'attributes'),'transpose')
                        field(trans,'chromatic',0)
                        field(trans,'octave-change',wanted)
                        transpose=wanted
                write_note(measures[k],pitch,boundary-cursor,ppq,cursor>start,boundary<stop,transpose)
                cursor=boundary
    ET.indent(score)
    return ET.ElementTree(score)
