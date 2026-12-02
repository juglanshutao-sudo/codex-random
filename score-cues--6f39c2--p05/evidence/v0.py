"""Bounded feasibility check for cross-voice cursor movement at a midbar cue."""
from fractions import Fraction
from xml.etree import ElementTree as ET

measure = ET.fromstring("""<measure>
  <attributes><divisions>6</divisions></attributes>
  <note><pitch/><duration>18</duration></note>
  <direction><direction-type><rehearsal>A</rehearsal></direction-type><offset>-12</offset></direction>
  <backup><duration>18</duration></backup>
  <note><pitch/><duration>8</duration><tie type="stop"/></note>
  <note><pitch/><duration>4</duration></note>
  <note><chord/><pitch/><duration>4</duration></note>
</measure>""")
cursor = Fraction(0)
attacks = []
for event in measure:
    if event.tag == "attributes":
        divisions = int(event.findtext("divisions"))
    elif event.tag == "direction":
        mark = cursor + Fraction(event.findtext("offset")) / divisions
    elif event.tag == "backup":
        cursor -= Fraction(event.findtext("duration")) / divisions
    elif event.tag == "note":
        chord = event.find("chord") is not None
        if not chord:
            onset = cursor
            cursor += Fraction(event.findtext("duration")) / divisions
        if event.find("tie[@type='stop']") is None:
            attacks.append(onset)
entry = min(t for t in attacks if t >= mark)
assert mark == 1 and entry == Fraction(4, 3)
assert sorted(set(attacks)) == [0, Fraction(4, 3)]
print(f"mark={mark} onset={entry} wait={entry-mark} quarter notes; two voices, one chord, one tie continuation")
