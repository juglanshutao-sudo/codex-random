"""Independent reviewer CLI custody, queue, rollback and process-race probe."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

E = Path(__file__).resolve().parent
P = E.parents[2]
LOG = []


def run(argv, expected=0):
    p = subprocess.run(argv, cwd=P, capture_output=True, text=True)
    LOG.append(dict(argv=[str(x) for x in argv], returncode=p.returncode,
                    expected=expected, stdout=p.stdout, stderr=p.stderr))
    (E/'commands.json').write_text(json.dumps(LOG, ensure_ascii=False, indent=2)+'\n')
    assert p.returncode == expected, LOG[-1]
    return json.loads(p.stdout) if p.stdout else None


def main():
    with tempfile.TemporaryDirectory(prefix='review-run-', dir=E) as folder:
        temp = Path(folder)
        db = temp/'counter.sqlite'
        def call(*args, at='08:00', code=0, target=None):
            stamp = ['--at', '2032-04-05T'+at+'Z'] if at is not None else []
            return run([sys.executable, 'desk.py', '--db', str(target or db), *stamp, *args], code)
        def reserve(key, target, start, end, wait=False):
            return call('reserve',key,'independent-review',target,
                        '2032-04-05T'+start+'Z','2032-04-05T'+end+'Z',*(['--wait'] if wait else []))
        call('asset','A','--clean','10')
        call('asset','B','--clean','5')
        call('kit','KIT','A','B')
        reserve('LOAN','KIT','09:00','10:00')
        reserve('KIT-WAIT','KIT','10:10','11:00')
        reserve('B-ONLY','B','10:10','11:00',True)
        call('checkout','LOAN',at='09:00')
        call('return','LOAN','A','--damage','broken mount',at='09:55')
        report=call('report',at=None)
        assert report['assets']['B']['holder']=='LOAN'
        assert report['bookings']['KIT-WAIT']['state']=='waiting'
        assert report['bookings']['B-ONLY']['state']=='reserved'
        call('return','LOAN','B',at='10:00')
        call('repair','A',at='10:05')
        report=call('report',at=None)
        assert report['bookings']['KIT-WAIT']['state']=='waiting'
        assert report['bookings']['B-ONLY']['state']=='reserved'
        call('checkout','B-ONLY',at='10:10')
        call('return','B-ONLY','B',at='10:20')
        before=call('audit',at=None)
        call('checkout','KIT-WAIT',at='10:24',code=2)
        assert call('audit',at=None)==before
        assert call('report',at=None)['at']=='2032-04-05T10:20Z'
        call('checkout','KIT-WAIT',at='10:25')
        call('return','KIT-WAIT','A',at='10:40')
        call('return','KIT-WAIT','A',at='10:40',code=2)
        call('return','KIT-WAIT','B',at='10:41')
        before=call('audit',at=None)
        call('kit','BROKEN','A','UNKNOWN',at='10:42',code=2)
        call('tick',at='10:40',code=2)
        assert call('audit',at=None)==before

        # Launch competing independent CLI processes, no Counter object shared.
        args=[]
        for key,target in [('RACE-KIT','KIT'),('RACE-A','A')]:
            args.append([sys.executable,'desk.py','--db',str(db),'--at','2032-04-05T10:42Z',
                         'reserve',key,'race',target,'2032-04-05T11:00Z','2032-04-05T12:00Z'])
        jobs=[subprocess.Popen(a,cwd=P,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for a in args]
        for a,job in zip(args,jobs):
            stdout,stderr=job.communicate(timeout=30)
            LOG.append(dict(argv=a,returncode=job.returncode,expected='one 0 and one 2',stdout=stdout,stderr=stderr))
        assert sorted(j.returncode for j in jobs)==[0,2]
        report=call('report',at=None)
        assert len([k for k in report['bookings'] if k.startswith('RACE-')])==1
        archive=temp/'archive.json'
        call('export',str(archive),at=None)
        raw=archive.read_bytes()
        call('export',str(archive),at=None,code=2)
        assert archive.read_bytes()==raw
        restored=temp/'restored.sqlite'
        call('import',str(archive),at=None,target=restored)
        assert call('report',at=None,target=restored)==report
        history=call('audit',at=None)
        assert call('audit',at=None,target=restored)==history
        forged=json.loads(raw)
        forged['records'][-1]['events']=[]
        bad=temp/'forged.json';bad.write_text(json.dumps(forged))
        empty=temp/'empty.sqlite'
        call('import',str(bad),at=None,target=empty,code=2)
        assert call('audit',at=None,target=empty)==[]
        (E/'final-report.json').write_text(json.dumps(report,indent=2)+'\n')
        (E/'verified-backup.json').write_bytes(raw)
        result={'commands':len(LOG),'atomic_failures_preserved_history':True,
                'race_exit_codes':sorted(j.returncode for j in jobs),
                'restore_report_and_audit_equal':True,'forged_restore_writes':0,
                'backup_sha256':hashlib.sha256(raw).hexdigest()}
        (E/'probe-result.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
