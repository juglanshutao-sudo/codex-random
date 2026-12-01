"""Read the performed-duration and layout subset of partwise MusicXML."""
import re
from dataclasses import dataclass, field
from fractions import Fraction as F
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, is_zipfile


class ScoreError(ValueError):
    pass


def number(raw, name, positive=True):
    raw = str(raw).strip()
    if len(raw) > 32 or not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)', raw):
        raise ScoreError(f'{name}: expected a decimal number, found {raw!r}')
    value = F(raw)
    if positive and value <= 0:
        raise ScoreError(f'{name}: expected a positive number')
    return value


def xml(data):
    if len(data) > 16_000_000:
        raise ScoreError('XML exceeds the supported 16 MB limit')
    if b'<!ENTITY' in data.upper().replace(b'\0', b''):
        raise ScoreError('XML entity declarations are unsupported')
    root = ET.fromstring(data)
    for node in root.iter():
        node.tag = node.tag.split('}')[-1]
    return root


def load(path):
    if path.stat().st_size > 32_000_000:
        raise ScoreError('Input exceeds the supported 32 MB limit')
    if not is_zipfile(path):
        return xml(path.read_bytes())
    with ZipFile(path) as z:
        def member(name):
            if z.getinfo(name).file_size > 16_000_000:
                raise ScoreError(f'{name}: MXL member exceeds 16 MB')
            return xml(z.read(name))
        roots = member('META-INF/container.xml').findall('rootfiles/rootfile')
        if not roots:
            raise ScoreError('MXL container has no rootfile')
        return member(roots[0].get('full-path',''))


@dataclass
class Measure:
    label: str
    length: F = F(0)
    notes: list = field(default_factory=list)
    anchors: list = field(default_factory=list)
    tempos: dict = field(default_factory=dict)
    page: bool = False
    system: bool = False
    repeat_start: bool = False
    repeat_count: int = 0


NAV = {'dacapo','dalsegno','tocoda','fine','coda','segno','time-only','forward-repeat'}
UNSUPPORTED = {'ending','segno','coda','measure-repeat','beat-repeat','senza-misura','slash','multiple-rest'}
BEATS = {'whole':F(4),'half':F(2),'quarter':F(1),'eighth':F(1,2),'16th':F(1,4),'32nd':F(1,8)}


def parse(root, part_id, bpm):
    if root.tag != 'score-partwise':
        raise ScoreError('Expected score-partwise MusicXML')
    parts = root.findall('part')
    if len(parts) != 1:
        if part_id is None:
            raise ScoreError('Choose a part with --part: ' + ', '.join(p.get('id','?') for p in parts))
    part = next((p for p in parts if part_id is None or p.get('id') == part_id),None)
    if part is None:
        raise ScoreError('Unknown or missing part')
    measures = []
    warnings = set()
    divisions = None
    for pos, elem in enumerate(part.findall('measure')):
        label = elem.get('number',str(pos+1))
        try:
            m, divisions = parse_measure(elem, label, divisions, bpm, warnings)
        except (ScoreError, ValueError) as exc:
            raise ScoreError(f'measure {label}: {exc}') from exc
        measures.append(m)
    if not measures:
        raise ScoreError('The selected part has no measures')
    if len(parts) > 1:
        warnings.add('Selected part uses score pagination. Confirm it matches the printed part.')
    return measures, sorted(warnings), part.get('id')


def parse_measure(elem, label, divisions, override, warnings):
    m = Measure(label)
    cursor = F(0)
    prev = None
    for node in elem.iter():
        if node.tag in UNSUPPORTED:
            raise ScoreError(f'{node.tag} requires manual review')
        if node.tag == 'sound' and NAV.intersection(node.attrib):
            raise ScoreError('sound navigation requires manual review')
        if node.tag in {'words','rehearsal','fermata','metronome','scordatura','other-direction'}:
            if node.tag != 'metronome':
                warnings.add(f'm.{label}: inspect {node.tag} and physical playing instructions.')
        if node.tag in {'grace','pedal'}:
            raise ScoreError(f'{node.tag} has performance-dependent timing; review manually')
    for item in elem:
        tag = item.tag
        if tag != 'note':
            prev = None
        if tag == 'print':
            if cursor or m.length:
                raise ScoreError('mid-measure print is unsupported')
            if item.get('blank-page','0') != '0':
                raise ScoreError('blank-page requires manual parity check')
            m.page |= item.get('new-page') == 'yes'
            m.system |= m.page or item.get('new-system') == 'yes'
        elif tag == 'attributes':
            value = item.findtext('divisions')
            if value is not None:
                divisions = number(value,'divisions')
        elif tag in ('note','backup','forward'):
            if divisions is None:
                raise ScoreError('duration has no preceding divisions')
            duration = number(item.findtext('duration'),'duration') / divisions
            if tag == 'note':
                chord = item.find('chord') is not None
                if chord and prev is None:
                    raise ScoreError('chord has no preceding note')
                start = prev if chord else cursor
                if item.find('rest') is None:
                    if item.find('pitch') is None and item.find('unpitched') is None:
                        raise ScoreError('note has no pitch, unpitched or rest')
                    attack = number(item.get('attack','0'),'attack',False) / divisions
                    release = number(item.get('release','0'),'release',False) / divisions
                    ties = {t.get('type') for t in item.findall('tie')}
                    if (attack and 'stop' in ties) or (release and 'start' in ties):
                        raise ScoreError('attack/release conflicts with a tied continuation')
                    onset, stop = start+attack, start+duration+release
                    if stop <= onset:
                        raise ScoreError('attack/release gives a nonpositive sounding duration')
                    m.notes.append((onset,stop))
                    step = item.findtext('pitch/step','')
                    alter = item.findtext('pitch/alter','0')
                    accidental = {'0':'','1':'#','-1':'b','2':'##','-2':'bb'}.get(alter,f'({alter})')
                    pitch = step+accidental+item.findtext('pitch/octave','') if step else 'unpitched'
                    m.anchors.append(dict(measure=label,voice=item.findtext('voice') or '?',
                                          staff=item.findtext('staff') or '1',pitch=pitch,
                                          sounding_note=len(m.notes)))
                elif any(number(item.get(k,'0'),k,False) for k in ('attack','release')):
                    raise ScoreError('attack/release on a rest requires manual review')
                if not chord:
                    cursor += duration
                prev = start
                m.length = max(m.length,start+duration)
            else:
                cursor += duration if tag == 'forward' else -duration
                if cursor < 0:
                    raise ScoreError('backup precedes measure start')
            m.length = max(m.length,cursor)
        elif tag == 'barline':
            for repeat in item.findall('repeat'):
                direction = repeat.get('direction')
                location = item.get('location','right')
                if direction == 'forward' and location == 'left' and not m.length:
                    m.repeat_start = True
                elif direction == 'backward' and location == 'right':
                    m.repeat_count = int(repeat.get('times','2'))
                    if not 1 <= m.repeat_count <= 32:
                        raise ScoreError('repeat count must be between 1 and 32')
                else:
                    raise ScoreError('mid-measure or unconventional repeat boundary')
        elif tag in ('sound','direction') and override is None:
            sound = item if tag == 'sound' else item.find('sound')
            mark = item.find('direction-type/metronome')
            rate = None
            if sound is not None and sound.get('tempo') is not None:
                rate = number(sound.get('tempo'),'tempo')
            elif mark is not None:
                unit = BEATS.get(mark.findtext('beat-unit'))
                dots = len(mark.findall('beat-unit-dot'))
                if unit is None or mark.find('per-minute') is None or len(mark.findall('beat-unit')) != 1:
                    raise ScoreError('metronome relation requires --bpm')
                rate = number(mark.findtext('per-minute'),'per-minute') * unit * (2-F(1,2**dots))
            if rate is not None:
                for offset in item.iter('offset'):
                    if number(offset.text,'tempo offset',False):
                        raise ScoreError('offset tempo change requires --bpm')
                m.tempos[cursor] = rate
    if not m.length:
        raise ScoreError('no measured duration')
    if any(a < 0 or b > m.length for a,b in m.notes):
        raise ScoreError('attack/release crosses a written measure boundary; review manually')
    return m, divisions


def unfold(measures):
    result = []
    start = None
    for index, m in enumerate(measures):
        if m.repeat_start:
            if start is not None:
                raise ScoreError(f'measure {m.label}: nested repeats require manual review')
            start = index
        result.append(index)
        if m.repeat_count:
            first = start if start is not None else 0
            if start is None and any(x.repeat_count for x in measures[:index]):
                raise ScoreError(f'measure {m.label}: ambiguous implicit repeat start')
            result.extend(list(range(first,index+1))*(m.repeat_count-1))
            start = None
        if len(result) > 30000:
            raise ScoreError('Expanded performance exceeds 30,000 measures')
    if start is not None:
        raise ScoreError(f'measure {measures[start].label}: unclosed forward repeat')
    return result


def seconds(measures, override):
    rate = override
    mapped = []
    for m in measures:
        marks = {} if override else m.tempos
        rate = marks.get(0,rate)
        if rate is None:
            raise ScoreError(f'measure {m.label}: no initial tempo; supply --bpm in quarter notes per minute')
        changes = sorted(marks)
        positions = sorted({F(0),m.length,*changes,*[t for note in m.notes for t in note]})
        last = elapsed = F(0)
        times = {}
        for point in positions:
            elapsed += (point-last)*60/rate
            times[point] = elapsed
            rate = marks.get(point,rate)
            last = point
        mapped.append((times[m.length],[(times[a],times[b]) for a,b in m.notes]))
    return mapped
