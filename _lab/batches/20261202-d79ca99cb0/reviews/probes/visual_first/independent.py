import csv,io,json,subprocess,sys,hashlib
from zipfile import ZipFile
from pathlib import Path
from tempfile import mkdtemp
base=Path(__file__).parent
def run(n,cmd,*args,stdin=None):
 a=subprocess.run([sys.executable,str(next(base.glob(n+'*'))/cmd),*map(str,args)],input=stdin,text=True,capture_output=True)
 return a.returncode,a.stdout,a.stderr
def test06():
 t=Path(mkdtemp(prefix='lord-')); print('CASE DIRECTORY',t)
 x=t/'fold.org'; x.write_text('* Shift\nCLOCK: [2024-04-07 01:00]--[2024-04-07 03:00] => 2:30\n** Proof\nCLOCK: [2024-04-07 01:50]--[2024-04-07 02:10] => 0:50\n** Correction\nCLOCK: [2024-04-07 01:55]--[2024-04-07 02:05] => 0:10\n* Broken\nCLOCK: [2024-10-06 02:10]--[2024-10-06 03:00]\n')
 for fold in ['reject','earlier','later']:
  rc,out,err=run('clock-fold','clock_fold.py',x,'--tz','Australia/Lord_Howe','--fold',fold,'--format','json'); assert rc==0
  p=t/(fold+'.json');p.write_text(out);d=json.loads(p.read_text());print(fold,d['totals'],[(i['line'],i['code']) for i in d['diagnostics']])
 print(run('clock-fold','clock_fold.py','-','--tz','Europe/London','--format','csv',stdin='CLOCK: [2024-07-01 22:00]--[2024-07-02 01:10]'))
 print(run('clock-fold','clock_fold.py',x,'--tz','Invalid/NoSuch'))
def test07():
 t=Path(mkdtemp(prefix='rdb-'));print('CASE DIRECTORY',t)
 rows=[['agency_cd','site_no','datetime','32_00060_cd','17_00060','tz_cd','32_00060','note'],['5s','15s','20d','8s','14n','6s','14n','160000s'],['USGS','001234','2023-11-05 01:30','A,e','000.90','EDT','Ice','Manual, code'],['USGS','001234','2023-11-05 01:30','','','EST','0.91','']]
 x=t/'user.rdb';save=lambda: x.write_bytes(b'\xef\xbb\xbf'+'\r\n'.join('\t'.join(r) for r in rows).encode())
 save(); z=t/'user.zip';out=t/'back.rdb';print(run('gage-columns','gage.py','inspect',x));print(run('gage-columns','gage.py','export',x,z));print(run('gage-columns','gage.py','verify',z));print(run('gage-columns','gage.py','restore',z,out));assert x.read_bytes()==out.read_bytes()
 with ZipFile(z) as f:
  a=list(csv.DictReader(io.StringIO(f.read('observations.csv').decode())));print([(r['descriptor'],r['value_raw'],r['qualifier_raw'],r['qualifier_status'],r['tz_cd']) for r in a])
 assert len(a)==4
 rows[2][-1]='x'*140000;save();z=t/'long.zip'; print('long',run('gage-columns','gage.py','export',x,z),run('gage-columns','gage.py','verify',z))
 rows[2].pop();save();print('bad',run('gage-columns','gage.py','export',x,t/'bad.zip'),(t/'bad.zip').exists())
def test08():
 t=Path(mkdtemp(prefix='stencil-'));print('CASE DIRECTORY',t)
 arrays=[]
 for deg in [60,240]:
  x=t/f'{deg}.reg';x.write_text(f'image;box(5,5,2,8,{deg})\n');ed=t/str(deg)
  print(run('aperture-stencil','stencil.py','compile',x,'--width',9,'--height',9,'--output',ed));print('probe',deg,run('aperture-stencil','stencil.py','probe',ed,7,5))
  arrays.append((ed/'mask.fits').read_bytes()[2880:2961])
 print('changed pixels',[(j%9+1,j//9+1,a,b) for j,(a,b) in enumerate(zip(*arrays)) if a!=b])
 x=t/'bad.reg'; x.write_text('physical;circle(5,5,1)');print('bad',run('aperture-stencil','stencil.py','compile',x,'--width',9,'--height',9,'--output',t/'bad'),(t/'bad').exists())
 ed=t/'60';p=ed/'source.reg';p.write_text(p.read_text()+'# edited\n');print('integrity',run('aperture-stencil','stencil.py','probe',ed,5,5))
if __name__=='__main__':globals()['test'+sys.argv[1]]()
