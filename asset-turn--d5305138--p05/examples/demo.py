"""Run a morning equipment-desk scenario against fresh local SQLite files."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

DESK = Path(__file__).resolve().parents[1] / "desk.py"


def run(folder):
    db = folder / 'desk.sqlite'
    saved = folder / 'counter.json'
    trace = []

    def call(*args, at=None, reject=False):
        clock = ['--at', stamp(at)] if at else []
        cmd = [sys.executable, str(DESK), '--db', str(db), *clock, *map(str,args)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if reject:
            assert result.returncode == 2, result
            trace.append(dict(command=args[0], rejected=result.stderr.strip()))
            return
        if result.returncode:
            raise RuntimeError(result.stderr)
        return json.loads(result.stdout)

    def stamp(hhmm):
        return '2030-05-04T' + hhmm + 'Z'

    def act(t, *args):
        result = call(*args, at=t)
        trace.append(dict(at=t, command=args[0], events=result['events']))

    act('08:00','asset','CAM-7','--clean','15')
    act('08:00','asset','MIC-2','--clean','5')
    act('08:00','kit','FIELD','CAM-7','MIC-2')
    act('08:01','reserve','A','Mina','FIELD',stamp('09:00'),stamp('10:00'))
    act('08:02','reserve','B','Luis','FIELD',stamp('10:15'),stamp('11:00'))
    act('08:03','reserve','C','Kai','MIC-2',stamp('10:15'),stamp('10:40'),'--wait')
    before = call('audit')
    call('adjust','B',stamp('10:14'),stamp('11:00'),at='08:04',reject=True)
    assert before == call('audit')
    act('09:00','checkout','A')
    act('09:40','return','A','CAM-7','--damage','cracked mount')
    partial = call('report')
    assert partial['assets']['MIC-2']['holder'] == 'A'
    assert partial['bookings']['B']['state'] == 'waiting'
    assert partial['bookings']['C']['state'] == 'reserved'
    act('09:55','return','A','MIC-2')
    act('10:01','repair','CAM-7')
    # C is using a member of FIELD; repair alone cannot assemble the kit.
    assert call('report')['bookings']['B']['state'] == 'waiting'
    act('10:03','cancel','C')
    assert call('report')['bookings']['B']['state'] == 'reserved'
    act('10:15','checkout','B')
    act('10:40','return','B','MIC-2')
    act('10:45','return','B','CAM-7')
    act('11:00','tick')
    final, history = call('report'), call('audit')
    assert all(a['status']=='available' for a in final['assets'].values())
    call('export',saved)
    db = folder / 'restored.sqlite'
    call('import',saved)
    assert call('report') == final and call('audit') == history
    return dict(scenario="Field kit handover", operations=len(history), trace=trace,
                restored_equal=True, final=final)


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        print(json.dumps(run(Path(tmp)), ensure_ascii=False, indent=2))
