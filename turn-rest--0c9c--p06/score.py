"""Measure-aligned note occupancy and a piecewise-constant quarter-note clock."""
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass, field
from fractions import Fraction as F
import copy
import io
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile


class ScoreError(ValueError):
    pass


def num(value, name, positive=False):
    try:
        text = str(value).strip()
        if len(text) > 50 or 'e' in text.lower():
            raise ValueError
        x = F(text)
        if positive and x <= 0:
            raise ValueError
        return x
    except (ValueError, ZeroDivisionError):
        raise ScoreError(f'{name} 数值无效（{value}）') from None


LIMIT = 24 * 1024 * 1024


def parse_xml(data):
    # Reject custom entity declarations. External MusicXML DOCTYPEs are common.
    if b'<!ENTITY' in data.replace(b'\0', b'').upper():
        raise ScoreError('请另存无自定义实体的 MusicXML。')
    return ET.fromstring(data)


def load(path):
    path = Path(path)
    if path.stat().st_size > LIMIT:
        raise ScoreError('输入超过 24 MiB，请导出单独分谱。')
    data = path.read_bytes()
    if data.startswith(b'PK'):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            def member(name):
                info = z.getinfo(name)
                if info.file_size > LIMIT:
                    raise ScoreError('解压后谱面超过 24 MiB，请导出单独分谱。')
                return z.read(info)
            try:
                manifest = parse_xml(member('META-INF/container.xml'))
                item = manifest.find('.//{*}rootfile')
                if item is None or not item.get('full-path'):
                    raise ScoreError('MXL 容器缺少根乐谱，请重新导出。')
                data = member(item.get('full-path'))
            except KeyError:
                raise ScoreError('MXL 容器的根乐谱或清单缺失，请重新导出。') from None
    original = parse_xml(data)
    root = copy.deepcopy(original)
    prefix = root.tag.rpartition('}')[0] + '}' if root.tag.startswith('{') else ''
    if prefix:
        for e in root.iter():
            e.tag = e.tag.removeprefix(prefix)
    if root.tag != 'score-partwise' or len(root.findall('part')) != 1:
        raise ScoreError('请从记谱软件导出一名演奏者的 score-partwise 分谱，双谱表放在同一 part。')
    return root, original, prefix


@dataclass
class Note:
    start: F
    end: F
    label: str
    ties: tuple
    key: tuple


@dataclass
class Bar:
    label: str
    start: F
    end: F
    notes: list = field(default_factory=list)
    caveats: list = field(default_factory=list)


UNITS = {'whole': 4, 'half': 2, 'quarter': 1, 'eighth': F(1, 2),
         '16th': F(1, 4), '32nd': F(1, 8), '64th': F(1, 16)}


def tempo_event(e, pos, div):
    sound = e if e.tag == 'sound' else e.find('sound')
    metro = e.find('direction-type/metronome')
    off = e.find('offset')
    if sound is not None and sound.get('tempo') is not None:
        local = sound.find('offset')
        if local is not None:
            pos += num(local.text, 'sound offset') / div
        elif off is not None and off.get('sound') == 'yes':
            pos += num(off.text, 'direction offset') / div
        return pos, num(sound.get('tempo'), 'tempo', True)
    if metro is not None:
        unit = UNITS.get(metro.findtext('beat-unit'))
        if unit is None or metro.findtext('per-minute') is None:
            raise ScoreError('速度关系无法换算，请补上数值 sound tempo。')
        dots = len(metro.findall('beat-unit-dot'))
        if off is not None:
            pos += num(off.text, 'metronome offset') / div
        return pos, num(metro.findtext('per-minute'), 'per-minute', True) * unit * (2 - F(1, 2**dots))


def read_score(root, fallback):
    bars, tempo, warnings = [], {}, set()
    div = None
    base = F(0)
    part = root.find('part')
    for ordinal, m in enumerate(part.findall('measure'), 1):
        label = m.get('number', str(ordinal))
        pos = extent = F(0)
        chord_at = None
        notes, caveats, changes = [], set(), []
        for e in m:
            if e.tag != 'note':
                chord_at = None
            if e.tag == 'attributes':
                value = e.findtext('divisions')
                if value is not None:
                    if pos != 0 and div is not None and num(value, 'divisions') != div:
                        raise ScoreError(f'小节 {label} 中途改变 divisions，请分割在小节线。')
                    div = num(value, 'divisions', True)
                if any(e.find('.//' + tag) is not None for tag in ('measure-repeat', 'beat-repeat', 'slash')):
                    raise ScoreError(f'小节 {label} 有缩记，请展开为音符后导出。')
            if e.tag in ('backup', 'forward', 'note') and div is None:
                raise ScoreError(f'小节 {label} 在首个时值前缺少 divisions。')
            if e.tag in ('backup', 'forward'):
                delta = num(e.findtext('duration'), 'duration', True) / div
                pos += delta if e.tag == 'forward' else -delta
                if pos < 0:
                    raise ScoreError(f'小节 {label} 的 backup 越过起点，请检查声部时值。')
            elif e.tag == 'note':
                grace = e.find('grace') is not None
                delta = F(0) if grace else num(e.findtext('duration'), 'duration', True) / div
                if e.find('chord') is None:
                    chord_at = start = pos
                    pos += delta
                elif chord_at is not None:
                    start = chord_at
                else:
                    raise ScoreError(f'小节 {label} 的和弦缺少前置音符。')
                if grace:
                    caveats.add('倚音的实际占时需排练')
                if e.find('.//fermata') is not None:
                    caveats.add('延长记号的实际占时需排练')
                if e.find('rest') is None:
                    pitch = e.find('pitch')
                    if pitch is None and e.find('unpitched') is None:
                        raise ScoreError(f'小节 {label} 音符缺少 pitch/unpitched/rest。')
                    name = '打击音' if pitch is None else (pitch.findtext('step', '?') +
                        ({'1':'♯', '-1':'♭','0':''}.get(pitch.findtext('alter','0'), '('+pitch.findtext('alter','0')+')')) +
                        pitch.findtext('octave','?'))
                    staff, voice = e.findtext('staff','1'), e.findtext('voice','1')
                    ties = tuple(x.get('type') for x in e.findall('tie'))
                    notes.append(Note(base + start, base + start + delta,
                                      f'谱表 {staff} / 声部 {voice} / {name}', ties, (staff,voice,name)))
                extent = max(extent, start + delta)
            elif e.tag in ('direction','sound'):
                change = tempo_event(e, pos, div or F(1))
                if change:
                    changes.append(change)
            extent = max(extent, pos)
        if extent <= 0:
            raise ScoreError(f'小节 {label} 没有已知长度。请写出整小节休止或 forward。')
        for location, bpm in changes:
            if not 0 <= location <= extent:
                raise ScoreError(f'小节 {label} 速度标记的偏移超出小节。')
            point = base + location
            if point in tempo and tempo[point] != bpm:
                raise ScoreError(f'小节 {label} 同一位置的速度互相冲突。')
            tempo[point] = bpm
        if any(m.find('.//' + x) is not None for x in ('repeat','ending','segno','coda')) or any(
                any(k in s.attrib for k in ('dacapo','dalsegno','tocoda','fine')) for s in m.iter('sound')):
            warnings.add('含反复或跳转。报告按书写顺序计时，返跳所需翻页须另行排练。')
        bars.append(Bar(label, base, base + extent, notes, sorted(caveats)))
        base += extent
    if not bars:
        raise ScoreError('分谱没有小节。')
    if F(0) not in tempo:
        warnings.add(f'开头缺少速度标记，使用指定的每分钟 {fallback} 个四分音符。')
        tempo[F(0)] = fallback
    # Pair sounding ties at exact quarter positions. A hand or staff may
    # change across the barline, so a unique cross-staff pitch also qualifies.
    endpoints = defaultdict(list)
    for bar in bars:
        for note in bar.notes:
            if 'stop' in note.ties:
                endpoints[note.start, note.key[-1]].append(note)
    uncertain = set()
    for i, bar in enumerate(bars):
        for note in bar.notes:
            if 'start' not in note.ties:
                continue
            matches = endpoints[note.end, note.key[-1]]
            target = next((n for n in matches if n.key == note.key), None)
            if target is None and len(matches) == 1:
                target = matches[0]
            if target:
                matches.remove(target)
            else:
                uncertain.add(i)
    unmatched_stops = {id(n) for notes in endpoints.values() for n in notes}
    uncertain.update(i for i,b in enumerate(bars) if any(id(n) in unmatched_stops for n in b.notes))
    for i in sorted(uncertain):
        bars[i].caveats.append('延音起止无法逐项配对，请查原谱')
    if uncertain:
        warnings.add('延音配对待核的小节：' + '、'.join(bars[i].label for i in sorted(uncertain)) + '。')
    return bars, Clock(tempo), sorted(warnings)


class Clock:
    def __init__(self, tempo):
        self.points = sorted(tempo)
        self.bpms = [tempo[p] for p in self.points]
        self.elapsed = [F(0)]
        for i in range(1, len(self.points)):
            delta = self.points[i] - self.points[i-1]
            self.elapsed.append(self.elapsed[-1] + 60 * delta / self.bpms[i-1])

    def seconds(self, point):
        i = bisect_right(self.points, point) - 1
        return self.elapsed[i] + (point - self.points[i]) * 60 / self.bpms[i]
