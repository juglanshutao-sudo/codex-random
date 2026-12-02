import csv,io,sys,json,subprocess
from pathlib import Path
p=Path(sys.argv[1]).resolve()
raw=list(csv.reader((p/'examples/month-seam.epw').read_text().splitlines()))
for i in range(8,len(raw)):raw[i][6]='12.0';raw[i][21]='3'
raw[8][6]='1_2';raw[8][21]='1_1';raw[9][6]='+1.5e1';raw[9][21]='.5'
buf=io.StringIO();csv.writer(buf).writerows(raw)
f=Path('/tmp/review-p10/P08/repair-final.epw');f.write_text(buf.getvalue())
args=[sys.executable,'-B',str(p/'epw_gaps.py'),str(f),'--months','1','--fields','dry_bulb,wind_speed']
j=json.loads(subprocess.check_output(args+['--format','json']))
assert [(m['ok'],m['invalid']) for m in j['monthly']]==[(23,1),(23,1)]
r=list(csv.DictReader(io.StringIO(subprocess.check_output(args+['--format','repair-csv'],text=True))))
assert len(r)==1
r=r[0];assert r['slot']=='01/31 H01' and r['window_affected_field_hours']=='2'
ref=json.loads(r['source_rows_json']);assert ref[0]['line']==9 and ref[0]['raw']=={'dry_bulb':'1_2','wind_speed':'1_1'}
assert json.loads(r['reasons_json'])=={'dry_bulb':'invalid','wind_speed':'invalid'}
print('01/31 H01 rank 1: two invalid field-hours, L9 JSON preserves both underscore strings; adjacent +1.5e1 and .5 correctly valid.')
