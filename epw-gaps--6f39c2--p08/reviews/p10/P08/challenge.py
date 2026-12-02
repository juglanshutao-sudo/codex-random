import csv,io,sys,random,hashlib,json,subprocess
from pathlib import Path
src=Path(sys.argv[1]).resolve()
program=src/'epw_gaps.py'
base=Path('/tmp/p08-epw/phoenix.epw').read_bytes()
print('actual weather sha256',hashlib.sha256(base).hexdigest())
work=Path('/tmp/review-p10/P08')
def invoke(data,fields):
 f=work/'challenge.epw';f.write_bytes(data)
 r=subprocess.run([sys.executable,'-B',str(program),str(f),'--format','json','--fields',fields],capture_output=True)
 return r.returncode,json.loads(r.stdout) if r.returncode==0 else r.stderr.decode()
def enc(rows):
 out=io.StringIO();csv.writer(out,lineterminator='\n').writerows(rows);return out.getvalue().encode('utf8')
for seed in [17,39,61]:
 rows=list(csv.reader(base.decode('utf-8').splitlines()))
 headers=rows[:8];hourly=rows[8:]
 rng=random.Random(seed);alter=rng.sample(range(8760),89)
 absent=set(alter[:43]);duplicates=set(alter[43:60]);bad=set(alter[60:])
 result=[];oracle={}
 for i,row in enumerate(hourly):
  m=int(row[1]);c=oracle.setdefault(m,dict(absent=0,duplicate=0,invalid=0,ok=0))
  if i in absent:c['absent']+=1;continue
  if i in duplicates:c['duplicate']+=1;result.append(row.copy())
  elif i in bad:c['invalid']+=1;row[21]='broken'
  else:c['ok']+=1
  result.append(row)
 code,r=invoke(enc(headers+result),'wind_speed')
 assert code==0
 for m in r['monthly']:
  assert all(m[k]==v for k,v in oracle[m['month']].items())
 assert len(r['duplicates'])==17
 print(seed,'all 12 four-bin month counts match; 43 absent 17 duplicates 29 invalid')
rows=list(csv.reader((src/'examples/month-seam.epw').read_text().splitlines()))
rows[8][6]='1_2';rows[9][3]='0_2'
code,r=invoke(enc(rows),'dry_bulb');print('underscores',code, r['monthly'][0] if code==0 else r)
raw=(src/'examples/month-seam.epw').read_bytes();raw=raw.replace(b'COMMENTS 1,',b'COMMENTS 1,calibration\x85 note ',1)
code,r=invoke(raw,'dry_bulb');print('NEL within header',code,r['source'] if code==0 else r)
