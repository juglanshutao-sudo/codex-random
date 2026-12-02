"""Time-grid feasibility probe, including a sixteenth note and trailing silence."""
from fractions import Fraction as F
lengths = [F(3,16), F(1,16), F(1,4), F(1,4)]
offset, ticks, sheet = F(0), [], []
for length in lengths:
    ticks.append(1920 * offset)
    sheet.append(640 * offset / F(6,8))
    offset += length
ticks.append(1920 * offset)
sheet.append(640 * offset / F(6,8))
assert ticks == [0,360,480,960,1440]
assert all(x/640==t/1440 for x,t in zip(sheet,ticks))
print("MIDI tick boundaries:", ", ".join(map(str,ticks)))
print("SVG x boundaries on 640-unit bar:", ", ".join(map(str,sheet)))
print("written D4 / sounding D5:", 62, 62+12)
