"""Reproduce the unmodified mono FluteG6 PCM from Debian's TimGM6mb.sf2."""
from pathlib import Path
import hashlib
import struct
import sys
import wave

data = Path(sys.argv[1]).read_bytes()
# The exact distribution is pinned so the known RIFF chunk offsets are unambiguous.
digest = hashlib.sha256(data).hexdigest()
if digest != 'c5378b62028c920cb11e4803327983fee2f2cdff5dc89c708e39da417e51c854':
    raise SystemExit('Use the TimGM6mb.sf2 distribution pinned in provenance.md')
smpl = data.index(b'smpl') + 8
shdr = data.index(b'shdr') + 8
name, first, end, a, b, rate, *_ = struct.unpack_from('<20sIIIIIBbHH', data, shdr)
assert name.rstrip(b'\0') == b'FluteG6' and (a,b) == (3924,7954)
with wave.open(sys.argv[2],'wb') as wav:
    wav.setparams((1,2,rate,0,'NONE',''))
    wav.writeframes(data[smpl+2*first:smpl+2*end])
print(rate,end-first,a-first,b-first)
