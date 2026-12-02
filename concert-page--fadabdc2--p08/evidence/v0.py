"""Spike: show how XML order gives the wrong sounding pitch after a backup."""
from xml.etree import ElementTree as ET
from bisect import bisect_right

bar = ET.fromstring("""<measure>
<attributes><transpose><chromatic>-2</chromatic></transpose></attributes>
<note><duration>1</duration></note>
<attributes><transpose><chromatic>3</chromatic></transpose></attributes>
<note><duration>1</duration></note><backup><duration>2</duration></backup>
<note><duration>1</duration></note><note><duration>1</duration></note>
</measure>""")
cursor = 0
offset = 0
timeline = []
notes = []
for item in bar:
    if item.tag == 'attributes':
        offset = int(item.findtext('transpose/chromatic'))
        timeline.append((cursor, offset))
    elif item.tag == 'backup':
        cursor -= int(item.findtext('duration'))
    else:
        notes.append((cursor, 60 + offset))
        cursor += int(item.findtext('duration'))
resolved = [60 + timeline[bisect_right([t for t, _ in timeline], at) - 1][1] for at, _ in notes]
assert resolved == [58, 63, 58, 63]
print('All four written notes: C4 (60). Semitones, in original document order.')
print('One-pass current attribute: ', [p for _, p in notes])
print('Look up by musical position:', resolved)
