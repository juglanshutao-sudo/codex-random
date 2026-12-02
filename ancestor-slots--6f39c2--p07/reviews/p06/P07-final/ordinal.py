import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
cli=Path(sys.argv[1]).resolve()
families=[('F0','R',[('HUSB','A'),('WIFE','B')]),('FA','A',[('HUSB','X'),('WIFE','Y')]),
          ('FA2','A',[('WIFE','Y')]),('FB','B',[('HUSB','Y')]),
          ('FX','X',[('HUSB','T')]),('FY','Y',[('WIFE','T')])]
lines=['0 HEAD','1 GEDC','2 VERS 7.0']
for person in 'RABXYT':
 lines += [f'0 @{person}@ INDI','1 NAME '+person]
 for fid,child,parents in families:
  if child==person: lines += ['1 FAMC @'+fid+'@']
  if any(p==person for _,p in parents): lines += ['1 FAMS @'+fid+'@']
for fid,child,parents in families:
 lines += ['0 @'+fid+'@ FAM']+[f'1 {role} @{p}@' for role,p in parents]+['1 CHIL @'+child+'@']
lines+=['0 TRLR']
raw=('\n'.join(lines)+'\n').encode()
expected = [('F0','FA','FX'),('F0','FA','FY'),('F0','FA2','FY'),('F0','FB','FY')]
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'unequal.ged'
 p.write_bytes(raw)
 for ordinal, route in enumerate(expected,1):
  cmd=[sys.executable,'-B',str(cli),'trace',str(p),'R','T','--generation','3','--json','--ordinal',str(ordinal)]
  got=json.loads(subprocess.check_output(cmd))
  assert got['total']==4 and [s['family'].strip('@') for s in got['path']]==list(route)
  for step in got['path']:
   assert lines[step['famc_line']-1]=='1 FAMC '+step['family']
   assert lines[step['role_line']-1]=='1 '+step['role']+' '+step['parent']
  print(ordinal,'/'.join(route))
 cmd[-1]='5'
 bad=subprocess.run(cmd,capture_output=True)
 assert bad.returncode==2 and not bad.stdout
 print('fixture sha256',hashlib.sha256(raw).hexdigest(),'ordinal 5 exit',bad.returncode)
