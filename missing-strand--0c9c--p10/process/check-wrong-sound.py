"""Remux the released score with a silent AAC track; the normal check must reject it."""
import csv, sys, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from verify import load, soundtrack_check

release=ROOT/'release'
with (release/'events.csv').open() as f: events=[(int(e['first']),int(e['stop'])) for e in csv.DictReader(f)]
with tempfile.TemporaryDirectory() as temp:
    wrong=Path(temp)/'wrong.mp4'
    subprocess.run(['ffmpeg','-v','error','-i',str(release/'moving-score.mp4'),'-f','lavfi','-i',
                    'anullsrc=channel_layout=mono:sample_rate=32000','-map','0:v','-map','1:a',
                    '-c:v','copy','-c:a','aac','-t','36',str(wrong)],check=True)
    try:
        soundtrack_check(wrong,load(release/'01-missing-strand.wav'),events)
    except ValueError as err:
        if 'soundtrack differs' not in str(err): raise
        print(f'Same 36 s video + silent AAC correctly rejected: {err}')
    else:
        raise SystemExit('ERROR: wrong soundtrack passed')
