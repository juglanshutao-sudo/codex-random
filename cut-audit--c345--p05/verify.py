"""Run from this directory with Python 3.10+; never writes to the input."""
import csv
import hashlib
import io
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.dont_write_bytecode = True
from check_clock import verify_clock

ROOT = Path(__file__).resolve().parent
UP = ROOT / 'evidence/upstream'
def run(source, rate='24', fmt='json', status=0, mode=None):
    args = [sys.executable, str(ROOT/'cut_audit.py'), str(source), '--rate', rate, '--format', fmt]
    if mode:
        args += ['--mode', mode]
    cp = subprocess.run(args, text=True, encoding='utf-8', capture_output=True,
                        env={**os.environ, 'PYTHONDONTWRITEBYTECODE':'1'})
    assert cp.returncode == status, (args, cp.returncode, cp.stdout, cp.stderr)
    return json.loads(cp.stdout) if fmt == 'json' and cp.stdout else cp.stdout

def verify():
    print('DF clock', verify_clock())
    digests = {
        '25fps.edl': 'a5e260114ce76268818f3b5a5bee4eca17c8921ad30bb8af918c965b60ab5edd',
        'premiere_example.edl': 'cbe0d9b888915118b04d5c11f7173274cfededf67b1154429120f70736a7eed3',
        'avid_example.edl': '74d6a91d1d74f682c3f5d0a1ce68204d968a3cef02a930e9e8257aa989e341de',
        'gap_test.edl': 'abfb492a5dafefc7c2f9866c1aba9edecc471905169469d4ad7b36b998f05709',
    }
    for file, checksum in digests.items():
        assert hashlib.sha256((UP/file).read_bytes()).hexdigest() == checksum
    for editor in ('avid','premiere'):
        r = run(UP/f'{editor}_example.edl')
        assert [c['record_duration'] for c in r['cuts']] == [31,50]
        assert all(c['clip'] for c in r['cuts']) and not r['issues']
    r = run(UP/'25fps.edl','25')
    assert sum(c['record_duration'] for c in r['cuts']) == 496
    g = run(UP/'gap_test.edl',status=1)
    assert [(i['code'],i['frames']) for i in g['issues']] == [('GAP',16),('GAP',38)]
    assert g['cuts'][0]['clip']=='shot1'
    handoff = ROOT/'evidence/handoff.edl'
    r = run(handoff,'30000/1001',status=1)
    by_code={i['code']:i for i in r['issues']}
    assert set(by_code)=={'GAP','OVERLAP','DURATION_MISMATCH','UNSUPPORTED_EVENT'}
    for code in ('GAP','OVERLAP'):
        assert by_code[code]['frames']==1
    assert [c['line'] for c in r['cuts']]==[3,6,7,10]
    assert r['cuts'][0]['source_duration']==3 and r['cuts'][-1]['black']
    shotlist=list(csv.DictReader(io.StringIO(run(handoff,'30000/1001','csv',1))))
    assert len(shotlist)==4 and shotlist[0]['clip']=='站台, 全景'
    print('4 pinned external fixtures; DF handoff with CSV round-trip: PASS')
    with TemporaryDirectory() as directory:
        source=Path(directory)/'case.edl'
        def trial(body, status=1, rate='24', mode=None):
            source.write_text(body,encoding='utf-8')
            result=run(source,rate=rate,status=status,mode=mode)
            assert source.read_text(encoding='utf-8')==body
            return result
        tc=lambda n: f'00:00:{n//24:02}:{n%24:02}'
        def event(num, start, end, track='V'):
            return f'{num:03d} R {track} C {tc(0)} {tc(end-start)} {tc(start)} {tc(end)}\n'
        audio_gap=(ROOT/'evidence/audio-layback.edl').read_text()
        actual=trial(audio_gap)
        assert [(i['code'], i['frames']) for i in actual['issues']]==[('GAP',12)]
        assert actual['audio_annotations'][0]['line']==5 and actual['segments'][0]['covered']==48
        clean=event(1,0,8)+event(2,0,8,'AA')+'AUD 3\n'+event(3,8,14)
        assert trial(clean,0)['segments'][0]['gap_frames']==0
        for loose in ('AUD 3\n','AUD -3\n'):
            assert trial(event(1,0,8)+loose+event(2,20,25))['barriers']==1
        case=trial(event(1,0,22)+event(2,4,7)+event(3,11,14)+event(4,22,25))
        assert [(i['code'],i.get('frames')) for i in case['issues']]==[('OVERLAP',3),('OVERLAP',3)]
        assert case['segments'][0]['extra_layers']==6 and case['segments'][0]['covered']==25
        for middle,code in [('002 AX V C broken\n','MALFORMED_EVENT'),('junk\n','UNKNOWN_LINE'),
                              (event(2,9,14)+'M2 R 12.0 00:00:00:00\n','UNSUPPORTED_EVENT')]:
            case=trial(event(1,0,3)+middle+event(3,23,25))
            assert [i['code'] for i in case['issues']]==[code]
        bad=trial('FCM: DROP FRAME\n001 R V C 00:01:00;00 00:01:00;03 00:00:00;00 00:00:00;03\n',rate='29.97')
        assert [i['code'] for i in bad['issues']]==['INVALID_TIMECODE','NO_PICTURE_CUTS']
        assert trial(event(1,0,3),rate='29.97')['issues'][0]['code']=='COUNT_MODE'
        assert trial(event(1,0,3),0,rate='29.97',mode='ndf')['mode']=='ndf'
        assert trial('FCM: DROP FRAME\n'+event(1,0,3))['issues'][0]['code']=='COUNT_MODE'
        assert 'NO_PICTURE_CUTS' in [i['code'] for i in trial('')['issues']]
        assert trial(event(1,0,3)+event(2,0,3,'A')+event(3,3,6),0)['cuts'][-1]['line']==3
        print('nested interval, cut barriers, mode conflicts, invalid labels, empty input, audio, immutability: PASS')
    run(UP/'missing.edl',status=2,fmt='text')
    run(UP/'25fps.edl',rate='0',status=2,fmt='text')
    print('usage and I/O exit code: PASS')

if __name__=='__main__':
    verify()
