import json
from pathlib import Path
import subprocess
import sys
import tempfile


def run(code, name, local, mpeg, settings, count, local_cue_hours=0):
    with tempfile.TemporaryDirectory() as temp:
        d = Path(temp)
        (d / 'index.m3u8').write_text('#EXTM3U\n#EXT-X-TARGETDURATION:4\n#EXTINF:4,\na.vtt\n#EXTINF:4,\nb.vtt\n#EXT-X-ENDLIST\n')
        cue = '00:00:03.000 --> 00:00:05.000 {}\nsame words\n'
        for file, timestamp, ticks, controls, copies in [
            ('a', '00:00:00.000', 0, 'line:80% align:start', 2),
            ('b', local, mpeg, settings, count)]:
            (d / (file + '.vtt')).write_text(f'WEBVTT\nX-TIMESTAMP-MAP=LOCAL:{timestamp},MPEGTS:{ticks}\n\n' +
                                              '\n'.join(cue.format(controls).replace('00:00:', f'{local_cue_hours:02}:00:' if file == 'b' else '00:00:') for _ in range(copies)))
        p = subprocess.run([sys.executable, str(code), d/'index.m3u8', d/'out'], capture_output=True, text=True)
        ledger = json.loads((d/'out'/'ledger.json').read_text()) if p.returncode == 0 else {}
        print(name, 'exit', p.returncode, 'cues', len(ledger.get('cues', [])),
              'ticks', [q['start_ticks'] for q in ledger.get('cues', [])], 'removed', ledger.get('copies_removed'), 'diagnostic', p.stderr.strip())


code = Path(sys.argv[1]).resolve()
run(code, 'multiset', '00:00:00.000', 0, 'line:80% align:start', 1)
run(code, 'equivalent-map', '14:00:00.000', 4536000000, 'line:80% align:start', 1)
run(code, 'equivalent-settings', '00:00:00.000', 0, 'align:start line:80%', 1)
run(code, 'changed-settings', '00:00:00.000', 0, 'align:end line:80%', 1)

run(code, 'relabeled-local-timeline', '14:00:00.000', 0, 'line:80% align:start', 1, 14)
