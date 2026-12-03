from pathlib import Path
import subprocess,json,sys
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
def run(args,expected=0,book='real.sqlite',js=True):
 command=[sys.executable,'mixwater.py','--book',str(out/book)]+(['--json'] if js else [])+args.split()
 r=subprocess.run(command,cwd=root,capture_output=True,text=True)
 print('$', ' '.join(command[1:]),'\nexit',r.returncode,r.stderr.strip() if r.returncode else '',flush=True)
 assert r.returncode==expected,(r.stdout,r.stderr)
 return (json.loads(r.stdout if not r.returncode else r.stderr) if js else r.stdout)
def write(name,obj):(out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2))
d=run('demo');assert(d['water'],d['factor_median_delta'])==(63,23)
run('import examples/published.json');d=run('history summer-baguettes');print('reported readings',d['runs'][0]);assert d['runs'][0]['factor_delta']==23
result=run('plan summer-baguettes --unit F --room 73 --flour 73 --preferment 76 --target 77 --available 60 70')
write('reported-plan.json',result);assert result['availability']['median_status']=='within' and result['sample_count']==1
d=run('plan summer-baguettes --unit F --room 73 --flour 73 --target 77',expected=2);print(d)
run('profile shift --mode straight --recipe White --mixer Spiral --schedule slow7 --load 900g')
run('record shift r1 --on 2026-12-01 --unit F --room 74 --flour 72 --water 58 --actual 76')
d=run('plan shift --unit C --room 23.333333333333 --flour 22.222222222222 --target 24.444444444444 --available 15 20')
print('Cross-unit plan',d['water'],d['factor_median_delta'],d['availability']);assert abs(d['water']-14.44444444)<1e-6 and d['availability']['median_status']=='below'
backup=run('export');write('backup.json',backup)
run('import '+str(out/'backup.json'),book='restored.sqlite');assert run('export',book='restored.sqlite')==backup
d=run('plan summer-baguettes --unit F --room 90 --flour 90 --preferment 90 --target 77',js=False)
(out/'hot-kitchen-ticket.txt').write_text(d);print(d);assert '15 °F' in d and '建议用水' in d
bad=run('plan summer-baguettes --unit F --room 90 --flour 90 --preferment 90 --target 77')
write('hot-kitchen-plan.json',bad);assert bad['water']==15 and bad['availability'] is None;print('Machine ticket:',list(bad.keys()))
