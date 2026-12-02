import json
import subprocess
import sys
import tempfile
from pathlib import Path

script = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root/'index.m3u8').write_text('#EXTM3U\n#EXT-X-TARGETDURATION:4\n#EXTINF:4,\none.vtt\n#EXTINF:4,\ntwo.vtt\n#EXT-X-ENDLIST\n')
    (root/'one.vtt').write_text('WEBVTT\nX-TIMESTAMP-MAP=LOCAL:00:00:00.000,MPEGTS:20000\n\n00:00:03.125 --> 00:00:05.250\nsea<00:00:03.999> foam<00:00:04.012>\n')
    # +65 minutes to every local label, unchanged presentation at the same MPEGTS.
    (root/'two.vtt').write_text('WEBVTT\nX-TIMESTAMP-MAP=LOCAL:01:05:00.000,MPEGTS:20000\n\n01:05:03.125 --> 01:05:05.250\nsea<01:05:03.999> foam<01:05:04.012>\n')
    r = subprocess.run([sys.executable, script, root/'index.m3u8', root/'out'], text=True, capture_output=True)
    print('exit',r.returncode, r.stderr.strip())
    text = (root/'out'/'track.vtt').read_text()
    ledger = json.loads((root/'out'/'ledger.json').read_text())
    print(text.strip(), 'starts', [c['start_ticks'] for c in ledger['cues']], 'copies_removed', ledger['copies_removed'])
    assert 'sea<00:00:03.999> foam<00:00:04.012>' in text and ledger['copies_removed'] == 1
    assert [c['start_ticks'] for c in ledger['cues']] == [281250]
