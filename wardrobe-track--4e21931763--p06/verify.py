"""End-to-end rehearsal, corrupt-file recovery and output replay, inside an isolated directory."""
import csv
import json
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import tempfile

from wardrobe import csv_rows, FIELDS

HERE = Path(__file__).resolve().parent


def run(*args, expect=0, contains=''):
    result = subprocess.run([sys.executable,'-B',str(HERE/'wardrobe.py'),*map(str,args)],
                            capture_output=True,text=True)
    output = result.stdout+result.stderr
    assert result.returncode == expect and contains in output, (args,result.returncode,output)
    return output


def save_rows(path, rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        writer = csv.DictWriter(f,FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        venue, calls, plan, html = [work/n for n in ('venue.json','calls.csv','plan.json','sheet.html')]
        base = json.loads((HERE/'demo/venue.json').read_text())
        rows = csv_rows(HERE/'demo/calls.csv')
        venue.write_text(json.dumps(base))
        save_rows(calls,rows)
        print(run('plan',venue,calls,plan,'--crew',3).strip())
        initial = plan.read_bytes()
        data = json.loads(initial)
        assert all(pos.get('rack') in base['places'] for pos in data['final'].values())
        all_slots = [s for t in data['tracks'] for s in t]
        assert len(all_slots)==len({s['slot'] for s in all_slots})==14
        assert any(s['arrival'] and s['arrival']['slack']==0 for s in all_slots)
        for j in data['calls']:
            assert len([s for s in all_slots if s['call']==j['id']])==len(j['duties'])
        assert next(j for j in data['calls'] if j['id']=='Q07')['on']==['linen coat','harbour badge']
        run('reopen',plan,'--html',html)
        assert html.read_bytes()==(HERE/'demo/dresser-sheets.html').read_bytes()
        assert json.loads((HERE/'demo/plan.json').read_bytes())==data
        print('Saved sources and derived JSON replayed; every one of 14 distinct duties is covered. HTML exactly matches published demo.')
        closed = work/'closed.json'
        subprocess.run([sys.executable,'-B',str(HERE/'demo/revision.py'),closed],check=True)
        print(run('plan',closed,calls,plan,'--crew',3,expect=3,contains='gap 10s, walk 35s').strip())
        assert plan.read_bytes()==initial
        revised = work/'revised.json'
        run('plan',closed,calls,revised,'--crew',4)
        diff = run('diff',plan,revised,contains='T06 · changed carry_path, carry_walk')
        assert diff == (HERE/'evidence/passage-diff.txt').read_text()
        bad = deepcopy(rows)
        bad[2]['start']='00:14'
        bad[2]['actor']='Mira'
        save_rows(calls,bad)
        print(run('plan',venue,calls,plan,expect=2,contains='Q03: Mira still in Q01').strip())
        assert plan.read_bytes()==initial
        bad=deepcopy(rows)
        bad[5]['carry']='linen coat'
        save_rows(calls,bad)
        print(run('plan',venue,calls,plan,expect=2,contains='Q07: harbour badge needed at rack Starboard wing; found rack Port wing').strip())
        bad=deepcopy(rows)
        bad[0]['look']='yellow slicker'
        save_rows(calls,bad)
        print(run('plan',venue,calls,plan,expect=2,contains='Q01: yellow slicker needed').strip())
        bad=deepcopy(rows)
        bad[5]['end']='04:39'
        save_rows(calls,bad)
        print(run('plan',venue,calls,plan,expect=2,contains='window is 9s').strip())
        bad=deepcopy(rows)
        bad[6]['start']='04:45'
        save_rows(calls,bad)
        print(run('plan',venue,calls,plan,expect=2,contains='found busy T06').strip())
        # A valid exact handoff: pieces returned as the next call begins.
        bad[6]['start']='05:15'
        save_rows(calls,bad)
        run('plan',venue,calls,work/'instant.json')
        # One-way and disconnected venue. Transfers cannot teleport.
        off = deepcopy(base)
        off['links'] = []
        venue.write_text(json.dumps(off))
        save_rows(calls,rows)
        print(run('plan',venue,calls,plan,expect=2,contains='T06: transfer').strip())
        venue.write_text(json.dumps(base))
        calls.write_text('bad,header\n')
        print(run('plan',venue,calls,plan,expect=2,contains='Expected CSV header').strip())
        assert plan.read_bytes()==initial
        data['minimum']=1
        tamper = work/'tampered.json'
        tamper.write_text(json.dumps(data))
        print(run('reopen',tamper,expect=2,contains='differs from its recomputed source').strip())
        save_rows(calls,rows)
        run('plan',venue,calls,plan)
        assert plan.read_bytes()==initial
        print('After correction the saved plan is byte-identical. Wrong/stale data never replaced the previous plan.')
        one=deepcopy(rows[0])
        one['duties']=''
        save_rows(calls,[one])
        run('plan',venue,calls,plan,'--crew',0,contains='0 dressers minimum')
        run('reopen',plan,'--html',html)
        assert 'self-dressed' in html.read_text()
        print('Zero-assistant change replayed with zero tracks.')
        print('PASS')


if __name__ == '__main__':
    main()
