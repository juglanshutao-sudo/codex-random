"""MusicXML 4.0 score-partwise output, preserving rests and sounded MIDI pitch."""
from bisect import bisect_right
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
    # Some readers apply only the final transposition in each measure. Keep a
    # constant written register until it cannot represent the next concert note.
    # Off-grid switches in extremely wide passages split all parts together.
    boundaries = set(range(0,end,bar)) | {end}
    changes = []
    for notes in tracks:
        transpose = -1 if min(n[2] for n in notes)<12 else 0
        registers = {0:transpose}
        for start,_,pitch,*_ in notes:
            if transpose == -1 and pitch+12>131:
                transpose=0
            elif transpose == 0 and pitch<12:
                transpose=-1
            else:
                continue
            registers[start]=transpose
            boundaries.add(start)
        changes.append(registers)
    grid=sorted(boundaries)
    marks={}
    for tick,name in sections:
        pos=grid[bisect_right(grid,tick)-1]
        marks.setdefault(pos,[]).append((tick-pos,name))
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
        registers=changes[index-1]
        measures=[]
        for k,pos in enumerate(grid[:-1]):
            m=field(part,'measure',number=str(k+1))
            if grid[k+1]-pos<bar:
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
            if pos in registers and (k or registers[pos]):
                attr=m.find('attributes')
                if attr is None:
                    attr=field(m,'attributes')
                trans=field(attr,'transpose')
                field(trans,'diatonic',0)
                field(trans,'chromatic',0)
                field(trans,'octave-change',registers[pos])
            if index==1:
                for offset,name in marks.get(pos,[]):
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
        transpose=registers[0]
        for start,stop,pitch in spans(notes,end):
            cursor=start
            while cursor<stop:
                k=bisect_right(grid,cursor)-1
                boundary=min(stop,grid[k+1])
                transpose=registers.get(grid[k],transpose)
                write_note(measures[k],pitch,boundary-cursor,ppq,cursor>start,boundary<stop,transpose)
                cursor=boundary
    ET.indent(score)
    return ET.ElementTree(score)
