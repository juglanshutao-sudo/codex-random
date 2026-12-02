"""An executable counter shift with saved plans and a competing reservation."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

DESK = Path(__file__).resolve().parents[1] / 'desk.py'


def stamp(clock):
    return '2032-04-05T' + clock + 'Z'


def run(folder):
    db = folder / 'counter.db'
    trace = []

    def cmd(op, *args, at=None, refusal=None):
        flags = ['--at',stamp(at)] if at else []
        process = subprocess.run([sys.executable, str(DESK), '--db', str(db), *flags, op, *args],
                                 text=True, capture_output=True)
        if refusal:
            if process.returncode != 2 or refusal not in process.stderr:
                raise RuntimeError(process.stderr or process.stdout)
            trace.append(dict(command=op, rejected=process.stderr.strip()))
            return
        if process.returncode:
            raise RuntimeError(process.stderr)
        return json.loads(process.stdout)

    cmd('asset','CAM','--clean','10',at='08:00')
    cmd('asset','MIC','--clean','5',at='08:00')
    cmd('kit','FIELD','CAM','MIC',at='08:00')
    cmd('reserve','R1','Lee','CAM',stamp('09:00'),stamp('09:20'),at='08:00')
    cmd('reserve','R2','Alex','MIC',stamp('09:42'),stamp('10:00'),at='08:00')
    request = ['FIELD','15',stamp('09:00'),stamp('11:00')]
    proposal = cmd('find-slot',*request)
    assert proposal['earliest'] == dict(start=stamp('10:05'),end=stamp('10:20'))
    trace.append(dict(command='find-slot', result=proposal))
    cmd('plan','shoot',*request,at='08:01')
    original = cmd('show-plan','shoot')
    cmd('reserve','OTHER','May','CAM',stamp('10:05'),stamp('10:25'),at='08:02')
    before = cmd('audit')
    cmd('book-plan','shoot','1','JOB','Tao',at='08:03',refusal='reserved by OTHER')
    assert cmd('audit') == before and cmd('show-plan','shoot') == original
    cmd('plan','shoot','FIELD','10',stamp('09:00'),stamp('11:30'),'--revision','1',at='08:03')
    revised = cmd('show-plan','shoot')
    assert revised['result']['earliest']['start'] == stamp('10:35')
    trace.append(dict(command='show-plan', result=revised))
    cmd('book-plan','shoot','2','JOB','Tao',at='08:04')
    cmd('checkout','JOB',at='10:35')
    cmd('return','JOB','CAM','--damage','loose mount',at='10:40')
    unknown = cmd('find-slot','FIELD','10',stamp('11:00'),stamp('12:00'))
    assert unknown['status'] == 'unknown' and unknown['unknown'][0]['kind'] == 'repair'
    cmd('tick',at='10:45')
    overdue = cmd('find-slot','FIELD','10',stamp('11:00'),stamp('12:00'))
    assert {r['kind'] for r in overdue['unknown']} == {'repair','overdue'}
    trace.append(dict(command='find-slot',result=overdue))
    cmd('repair','CAM',at='10:48')
    cmd('return','JOB','MIC',at='10:50')
    ready = cmd('find-slot','FIELD','10',stamp('10:50'),stamp('11:05'))
    assert ready['start_ranges'] == [dict(first=stamp('10:55'),last=stamp('10:55'))]
    trace.append(dict(command='find-slot',result=ready))
    snapshot, history = cmd('report'), cmd('audit')
    file = str(folder/'backup.json')
    cmd('export',file)
    db = folder/'restored.db'
    cmd('import',file)
    assert cmd('report') == snapshot and cmd('audit') == history and cmd('show-plan','shoot') == revised
    return dict(operations=len(history), verified_restored=True, trace=trace)


if __name__ == '__main__':
    with TemporaryDirectory() as temp:
        print(json.dumps(run(Path(temp)), ensure_ascii=False, indent=2))
