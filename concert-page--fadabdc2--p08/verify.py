"""Offline acceptance through the same command a score editor runs."""
import csv
import io
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EX = HERE / 'examples'
EVID = HERE / 'evidence'


def run(*args, error=None):
    result = subprocess.run([sys.executable, '-B', str(HERE / 'concert_page.py'), *args],
                            text=True, capture_output=True)
    if error is not None:
        assert result.returncode == 2 and error in result.stderr and not result.stdout, result
        return None
    assert result.returncode == 0 and not result.stderr, result
    return result.stdout


desk = EX / 'desk-check.musicxml'
events = run(desk)
assert events == (EVID / 'events.csv').read_text()
notes = list(csv.DictReader(io.StringIO(events)))
expected = [('A','0','1','Bb3','58'), ('A','0','2','D4','62'),
            ('A','1/3','4','G4','67'), ('A','1/3','5','Ab4','68'), ('A','1','3','F4','65'),
            ('B','0','1','D5','74'), ('B','0','3','Bb4','70'), ('B','1','2','C5','72'),
            ('B','1','4','F(+1/2)4','131/2'), ('A','0','1','A4','69')]
assert [tuple(r[k] for k in ('measure','quarter_onset','note_index','concert','semitone_C4_60'))
        for r in notes] == expected
assert [notes[i]['source'] for i in (4,5)] == ['R:m1:x7.1'] * 2
assert notes[1]['chord'] == '1' and notes[2]['kind'] == 'grace'
assert notes[-1]['declaration'] == 'undeclared' and notes[-2]['declaration'] == 'part'
assert notes[-1]['source'] == '' and notes[-2]['source'] == 'R:m2:x2.1'
assert run(desk,'--changes') == (EVID / 'changes.csv').read_text()
assert len(list(csv.DictReader(io.StringIO(run(desk, '--part', 'S'))))) == 1
run(desk, '--part', 'NO', error='unknown part ID')
print('PASS two-voice read, 10 hand-derived sounding events, inherited scope, CSV re-open, part filter')

parts = list(csv.DictReader(io.StringIO(run(EX / '72b-TransposingInstruments-Full.xml'))))
assert len(parts) == 11 and {r['semitone_C4_60'] for r in parts} == {'72'}
assert parts[9]['concert'] == 'B#4' and parts[9]['shift'] == '42'
change = list(csv.DictReader(io.StringIO(run(EX / '72c-TransposingInstruments-Change.xml'))))
assert [r['concert'] for r in change] == ['Eb4','Bb3','Bb3']
assert [r['part_name'] for r in change] == ['Clarinet in E♭','Clarinet in B♭','Clarinet in B♭']
print('PASS LilyPond 72b eleven-part sounding unison and 72c three bars across an instrument change')

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    path = d / 'copied.mxl'
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('META-INF/container.xml',
                         '<container><rootfiles><rootfile full-path="scores/desk.xml"/></rootfiles></container>')
        archive.write(desk, 'scores/desk.xml')
    assert run(path) == events
    broken = d / 'problem.xml'
    xml = desk.read_text()
    for content, reason in [
        (xml.replace('<backup><duration>6', '<backup><duration>300', 1), 'backup crosses'),
        (xml.replace('<chromatic>-2</chromatic>', '<chromatic>-2</chromatic><double above="sometimes"/>'), 'double above must be yes or no'),
        (xml.replace('<duration>3</duration>', '<duration>0</duration>'), 'duration must be positive'),
        ('<score-timewise/>', 'expected score-partwise'), ('<', 'unclosed token')]:
        broken.write_text(content)
        run(broken, error=reason)
    broken.write_text(xml.replace('<diatonic>-1</diatonic><chromatic>-2</chromatic>',
                                  '<chromatic>-1.5</chromatic>'))
    micro = next(csv.DictReader(io.StringIO(run(broken))))
    assert (micro['concert'], micro['semitone_C4_60'], micro['spelling']) == ('A(+3/2)3','117/2','chromatic-fallback')
    run(d / 'absent.xml', error='No such file')
    broken.write_text(xml)
    assert run(broken) == events
print('PASS MXL rootfile, malformed inputs, missing file, chromatic fallback, recovery and deterministic output')

review_fixtures = HERE / 'docs' / 'reviews' / 'P08-beta'
for name in ('first-voice', 'second-voice'):
    rows = list(csv.DictReader(io.StringIO(run(review_fixtures / (name + '.musicxml')))))
    d4 = next(row for row in rows if row['measure'] == '2' and row['written'] == 'D4')
    assert (d4['quarter_onset'], d4['concert'], d4['declaration']) == ('1', 'D4', 'undeclared'), d4
    assert rows[-1]['concert'] == 'Eb4' and rows[-1]['quarter_onset'] == '3/2'
print('PASS equivalent boundary divisions before either voice; onsets, provenance, concert pitch')

double_ex = EX / 'octave-desk.musicxml'
double_xml = double_ex.read_text()
double_output = run(double_ex)
double_rows = list(csv.DictReader(io.StringIO(double_output)))
check_fields = ('measure','quarter_onset','staff','concert','semitone_C4_60',
                'double_concert','double_semitone_C4_60','source')
assert [tuple(row[key] for key in check_fields) for row in double_rows] == [
    ('1','0','1','G2','43','G1','31','D:m1:x1.1'),
    ('1','0','2','E4','64','E3','52','D:m1:x1.1'),
    ('1','1','1','C5','72','C6','84','D:m1:x6.1'),
    ('1','1','2','G3','55','G2','43','D:m1:x1.1'),
    ('2','0','1','E(-1/2)4','127/2','E(-1/2)5','151/2','D:m1:x6.1'),
    ('2','1','1','E4','64','','','D:m2:x2.1'),
    ('2','1','2','G2','43','','','D:m2:x2.1'),
]
expected_changes = run(double_ex, '--changes')
assert [r['double_direction'] for r in csv.DictReader(io.StringIO(expected_changes))] == ['below','above','']
assert run(double_ex, '--part', 'D', '--doubling-columns') == double_output
for args, added in [((), ('double_concert','double_semitone_C4_60')), (('--changes',), ('double_direction',))]:
    legacy = csv.DictReader(io.StringIO(run(desk, *args)))
    extended = csv.DictReader(io.StringIO(run(desk, *args, '--doubling-columns')))
    assert extended.fieldnames == legacy.fieldnames + list(added)
    for row in extended:
        assert all(row[field] == '' for field in added)
assert double_output == (EVID / 'octave-events.csv').read_text()
assert expected_changes == (EVID / 'octave-changes.csv').read_text()
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    packed = d / 'octave.mxl'
    with zipfile.ZipFile(packed, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('META-INF/container.xml',
                         '<container><rootfiles><rootfile full-path="octave.xml"/></rootfiles></container>')
        archive.write(double_ex, 'octave.xml')
    assert run(packed) == double_output and run(packed, '--changes') == expected_changes
    copy = d / 'check.musicxml'
    copy.write_text(double_xml.replace('<double/>', '<double above="no"/>'))
    assert run(copy) == double_output
    for invalid, reason in [('<double above="1"/>', 'double above must be yes or no'),
                            ('<double above=""/>', 'double above must be yes or no'),
                            ('<double below="yes"/>', 'double accepts only the above attribute'),
                            ('<double>yes</double>', 'double element must be empty'),
                            ('<double><octave/></double>', 'double element must be empty'),
                            ('<double/><double/>', 'only one double')]:
        copy.write_text(double_xml.replace('<double/>', invalid))
        run(copy, error=reason)
    copy.write_text(double_xml.replace('<double above="yes"/>','<octave-change>-1</octave-change><double above="yes"/>'))
    row = list(csv.DictReader(io.StringIO(run(copy))))[2]
    assert (row['concert'],row['double_concert'],row['shift']) == ('C4','C5','-14')
    two_parts = desk.read_text().replace('<chromatic>-2</chromatic>', '<chromatic>-2</chromatic><double/>')
    copy.write_text(two_parts)
    assert run(copy, '--part','S') == run(desk, '--part','S')
    assert run(copy, '--part','S','--changes') == run(desk, '--part','S','--changes')
print('PASS octave doubling: W3C G2/G1, above/no, staff/part replacement, seven score events, MXL, validation and CSV compatibility')
