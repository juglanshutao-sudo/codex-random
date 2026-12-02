"""Independent byte oracle, ffprobe replay, recovery and release-output metadata."""
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

root=Path(sys.argv[1]).resolve()
def call(args,code=None):
    p=subprocess.run(args,capture_output=True,cwd=root,timeout=15)
    if code is not None:
        assert p.returncode==code,(p.args,p.returncode,p.stdout,p.stderr)
    return p
def retime(*args,code=0):
    return call([sys.executable,'retime.py',*map(str,args),'--json'],code)
def packets(path):
    p=call(['ffprobe','-v','error','-select_streams','s:0','-show_packets','-show_entries','packet=pts_time,duration_time','-of','json',path],0)
    return [(round(float(row['pts_time'])*1000),round(float(row['duration_time'])*1000)) for row in json.loads(p.stdout)['packets']]
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);v=root/'examples/river.vtt';table=root/'examples/landmarks.csv';file=d/'release.vtt'
    dry=json.loads(retime('check',v,table,'--details').stdout)
    wet=json.loads(retime('apply',v,table,file,'--details').stdout)
    assert {k:v for k,v in wet.items() if k!='mode'}=={k:v for k,v in dry.items() if k!='mode'}
    assert file.read_bytes()==(root/'evidence/river-release.vtt').read_bytes()
    expected=[(1000,4500),(6000,5100),(10500,2500),(13000,1500)]
    assert packets(file)==expected
    print('fixture native packets (start,duration) ms',expected,'inline/overlap/crossing',wet['inline_marks'],wet['overlap_starts'],wet['crossing_cues'])
    original=(b'\xef\xbb\xbfWEBVTT radio\r\n\r\nNOTE <00:01.000> copied\r\n\r\n'
              b'dialog\r\n00:00.100 --> 00:02.100 align:start\r\n'
              b'<v Jo>Now <00:01.000>switch &amp; hold\r\n\r\n'
              b'00:02.000 --> 00:03.000\r\nFine')
    subtitle=d/'program.vtt';subtitle.write_bytes(original)
    anchors=d/'cuts.csv';anchors.write_text('source_ms,target_ms\n0,75\n1000,1575\n3000,3575\n')
    checked=d/'new.vtt'
    a=json.loads(retime('apply',subtitle,anchors,checked,'--details').stdout)
    rendered=(original.replace(b'00:00.100 --> 00:02.100',b'00:00.225 --> 00:02.675')
             .replace(b'Now <00:01.000>',b'Now <00:01.575>')
             .replace(b'00:02.000 --> 00:03.000',b'00:02.575 --> 00:03.575'))
    assert checked.read_bytes()==rendered
    assert packets(checked)==[(225,2450),(2575,1000)]
    assert a['cue_timings'][0]['inline_ms']==[[1000,1575]]
    assert subtitle.read_bytes()==original
    print('independent cue timings',[(r['source_ms'],r['target_ms'],r['inline_ms']) for r in a['cue_timings']])
    invalid=retime('apply',v,root/'examples/too-fast.csv',file,'--replace',code=2)
    assert json.loads(invalid.stderr)['error']=='collision' and file.read_bytes()==(root/'evidence/river-release.vtt').read_bytes()
    print('collision rejected, previous release bytes survived')
    existing=d/'group-readable.vtt';existing.write_text('previous release');existing.chmod(0o644)
    p=retime('apply',v,table,existing,'--replace',code=None)
    print('regular existing 0644 replace',p.returncode,'after',oct(stat.S_IMODE(existing.stat().st_mode)))
    fifo=d/'pipeline.vtt';os.mkfifo(fifo)
    p=retime('apply',v,table,fifo,'--replace',code=None)
    print('existing FIFO replace',p.returncode,'after kind', 'FIFO' if stat.S_ISFIFO(fifo.stat().st_mode) else 'regular',
          json.loads(p.stderr)['error'] if p.stderr else None)
