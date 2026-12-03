"""Run from project root with a fresh output directory argument."""
import csv,io,json,subprocess,sys
from fractions import Fraction
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(parents=True)
sid='FDSN:XX_ABSENT__B_H_E'
def run(label,mode,start,end,file,code):
    target=out/(label+'.'+('json' if mode=='json' else 'csv'))
    with target.open('w') as f:
        p=subprocess.run([sys.executable,'seamseed.py','--window',start,end,'--expect-source',sid,'--format',mode,file],stdout=f,stderr=subprocess.PIPE)
    assert p.returncode==code,(p.returncode,p.stderr)
    with target.open() as f:return json.load(f) if mode=='json' else list(csv.DictReader(f))
def read_common(file,code,label):
    span=('2024-04-30T23:59:30Z','2024-05-01T00:03:30Z')
    d=run(label,'json',*span,file,code)
    days=run(label+'-days','daily-csv',*span,file,code)
    gaps=run(label+'-gaps','gap-csv',*span,file,code)
    for row in days:
        key=(row['source'],row['utc_date'])
        missing=sum(Fraction(g['duration_ns']) for g in gaps if (g['source'],g['utc_date'])==key)
        assert missing==Fraction(row['uncovered_ns'])==Fraction(row['duration_ns'])-Fraction(row['covered_ns'])
    print(label,'rows',len(days),'spans',len(gaps),'missing by source/date',[(r['source'],r['utc_date'],r['uncovered_ns']) for r in days])
    return d,gaps
_,good=read_common('data/ge-wlf.ms3',0,'good')
bad,gaps=read_common('demo/scenarios/bad-crc.ms3',1,'crc')
gap=next(g for g in gaps if g['duration_ns']=='20550000000')
print('excluded-gap witnesses',gap['left_offset'],gap['right_offset'])
leap=run('leap','json','2016-12-31','2017-01-01','data/ge-wlf.ms3',0)['window']['days']
r=next(r for r in leap if r['source']==sid)
assert r['uncovered_ns']=='86401000000000' and r['covered_ns']=='0'
print('whole absent leap day',r['uncovered_ns'],r['uncovered_intervals'][0]['kind'])
