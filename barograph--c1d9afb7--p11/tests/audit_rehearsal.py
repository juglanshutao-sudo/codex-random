"""Independent cross-format audit. Optional dependency: mido==1.3.3."""
from array import array
from fractions import Fraction
from pathlib import Path
import subprocess
import sys
import tempfile
import wave
from xml.etree import ElementTree as ET

from mido import MidiFile

ROOT=Path(__file__).resolve().parents[1]
NS={'s':'http://www.w3.org/2000/svg'}


def read_source(path):
    headers,rows={},[]
    for raw in path.read_text().splitlines():
        line=raw.strip()
        if not line or line.startswith('#'):
            continue
        if ':' in line:
            key,body=line.split(':',1)
            headers[key]=body.strip()
        else:
            rows.append(line.split('|'))
    return headers,rows


def printed_onsets(book):
    # The XML serializer's inline SVGs can be parsed independently of the HTML wrapper.
    text=book.read_text()
    found=set()
    for chunk in text.split('<svg ')[1:]:
        svg=ET.fromstring('<svg '+chunk.split('</svg>',1)[0]+'</svg>')
        for card in svg.findall('.//s:g[@class="measure"]',NS):
            for ev in card.findall('s:g[@class="event"]',NS):
                if ev.find('s:ellipse',NS) is not None:
                    found.add((int(card.get('data-measure')),int(ev.get('data-voice')),
                               Fraction(int(ev.get('data-tick')),32)))
    return found


def read_track(track):
    time=0
    records=[]
    for event in track:
        time+=event.time
        records.append((time,event))
    return records


def attacks(samples,rate):
    # Permit short zero crossings inside a single transient.
    previous=-rate
    starts=[]
    for i,value in enumerate(samples):
        if abs(value)>3:
            if i-previous>rate*.009:
                starts.append(i)
            previous=i
    return starts


def audit(source,work):
    def generate(extension,*options):
        out=work/('proof.'+extension)
        subprocess.run([sys.executable,'-B',ROOT/'barograph.py',source,out,*options],check=True,
                       stdout=subprocess.DEVNULL)
        return out
    headers,bars=read_source(source)
    midi=MidiFile(generate('mid'),charset='utf8')
    tracks=[read_track(track) for track in midi.tracks]
    ppq=midi.ticks_per_beat
    assert midi.type==1 and ppq==480
    num,den=map(int,headers['meter'].split('/'))
    bar_length=Fraction(num,den)*4*ppq
    tempo=next(ev.tempo for _,ev in tracks[0] if ev.type=='set_tempo')
    assert tempo==round(60_000_000/int(headers.get('tempo','96')))
    unit=Fraction(3 if den==8 and num in (6,9,12,15) else 1,den)
    signature=next(ev for _,ev in tracks[0] if ev.type=='time_signature')
    assert (signature.numerator,signature.denominator,signature.clocks_per_click)==(num,den,unit*96)
    names=[s.strip() for s in headers['voices'].split('|')]
    assert [t.name for t in midi.tracks]==[headers['title'],'Click',*names]
    ordered=[[] for _ in names]
    all_notes=set()
    printed=set()
    for m,bar in enumerate(bars,1):
        for lane,words in enumerate(bar):
            cursor=Fraction()
            for word in words.split():
                duration=Fraction(1,int(word.lstrip('r').rstrip('.')))
                if word.endswith('.'):
                    duration *= Fraction(3,2)
                if not word.startswith('r'):
                    start=m*bar_length+cursor*4*ppq
                    ordered[lane].extend([('note_on',start),('note_off',start+duration*4*ppq)])
                    printed.add((m,lane+1,cursor))
                    all_notes.add(start)
                cursor+=duration
            assert cursor==Fraction(num,den)
    assert printed==printed_onsets(generate('html'))
    assert printed==printed_onsets(generate('html','--paper','letter','--margin','35'))
    for expected,track in zip(ordered,tracks[2:]):
        actual=[(ev.type,tick) for tick,ev in track if ev.type in ('note_on','note_off')]
        assert actual==expected
    final=(len(bars)+1)*bar_length
    assert all(t[-1][0]==final and t[-1][1].type=='end_of_track' for t in tracks)
    markers=[(tick,ev.text) for tick,ev in tracks[0] if ev.type=='marker']
    assert markers==[(i*bar_length,f'M{i:02}' if i else 'Count-in') for i in range(len(bars)+1)]
    beat_ticks=int(unit*4*ppq)
    clicks=[(tick,ev.note) for tick,ev in tracks[1] if ev.type=='note_on']
    expected_clicks=list(range(0,int(final),beat_ticks))
    assert clicks==[(tick,77 if tick%bar_length==0 else 76) for tick in expected_clicks]
    with wave.open(str(generate('wav')),'rb') as wav:
        rate=wav.getframerate()
        clock=lambda t: round(Fraction(t*tempo*rate,1_000_000*ppq))
        assert abs(wav.getnframes()-clock(final))<=1
        audio=array('h',wav.readframes(wav.getnframes()))
        if sys.byteorder!='little':
            audio.byteswap()
        errors=[]
        for channel,ticks in enumerate((sorted(all_notes),expected_clicks)):
            observed=attacks(audio[channel::2],rate)
            assert len(observed)==len(ticks),(channel,len(observed),len(ticks))
            errors.extend(abs(frame-clock(tick)) for frame,tick in zip(observed,ticks))
        assert max(errors)<=1, max(errors)
    print(f"{headers['title']}: {len(names)} parts, {len(bars)} bars, {len(printed)} printed/MIDI notes, "
          f"{len(expected_clicks)} clicks, {len(markers)} markers; "
          f"observed PCM attacks {len(errors)}, worst timing error {max(errors)} sample(s)")


with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    audit(ROOT/'examples/relay.rhythm',work)
    compound=work/'compound.rhythm'
    compound.write_text('title: Compound proof\nvoices: Palm | Rim\nmeter: 6/8\ntempo: 73\n'
                        '8 8 8 r4. | r4. 4.\nr8 8 8 4. | 4. 4.\n')
    audit(compound,work)
