import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from examples.make_fixture import make
from framing import Page, scan

for name, data in make().items():
    events = list(scan(data, 65536))
    gaps = [e for e in events if not isinstance(e, Page)]
    accepted = [e for e in events if isinstance(e, Page)]
    print(name, 'accepted:', [(p.start, p.serial, p.sequence) for p in accepted], 'gaps:', gaps)
    if name == 'damaged.ogg':
        assert len(gaps) == 1 and gaps[0]['code'] == 'crc_mismatch'
        assert gaps[0]['rejected_candidates'] == 1
        assert not any(p.serial == 96 for p in accepted)
        assert accepted[4].serial == 17 and accepted[4].sequence == 3
