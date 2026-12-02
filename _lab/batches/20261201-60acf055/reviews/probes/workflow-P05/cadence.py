from collections import Counter
import gzip,json,subprocess,sys
from pathlib import Path
root=Path(sys.argv[1]); work=Path(sys.argv[2]); old=work.parent/'run-V1'/'two-stations.rnx'
archive=next((root/'examples').glob('*.gz'))
with gzip.open(archive,'rt') as f: lines=f.readlines()
def moment(line):
    p=line.split()
    return (int(p[4])*60+int(p[5]))*60+int(p[6].split('.')[0])
times=sorted({moment(line) for line in lines if line.startswith('>') and int(line[31])<2 and int(line[32:35])>0})
frequency=Counter(y-x for x,y in zip(times,times[1:]))
cad=json.loads((work/'ceda'/'summary.json').read_text())['file_cadence']
pairs=[(int(r['seconds']),r['pairs']) for r in cad['most_common']]
assert pairs==sorted(frequency.items(),key=lambda p:(-p[1],p[0]))[:5]
assert (sum(frequency.values()),len(frequency))==(cad['pair_count'],cad['distinct_spacings'])
for rec in cad['most_common']:
    a,b=rec['example_lines']
    assert moment(lines[b-1])-moment(lines[a-1])==int(rec['seconds'])
print('independent top spacings',pairs,'pairs',cad['pair_count'],'distinct',len(frequency),'all cited row pairs confirmed')
def invocation(file,name):
    return subprocess.run([sys.executable,'-B',root/'epoch_ribbon.py',file,'--out',work/name],capture_output=True,text=True)
result=invocation(old,'change-control'); assert result.returncode==2 and 'SECOND-STATION' in result.stderr and 'TRAINING' in result.stderr and 'line 18' in result.stderr and not (work/'change-control').exists()
same=work/'same-station.rnx'; same.write_text(old.read_text().replace(f"{'SECOND-STATION':60}MARKER NAME",f"{'TRAINING':60}MARKER NAME"))
result=invocation(same,'same-control')
assert result.returncode==0 and 'same marker TRAINING' in result.stdout and 'Coverage 2/2' in result.stdout
print('different station refused with both labels, same-station reoccupation accepted, both verified')
