import subprocess,tempfile,json
from pathlib import Path
from itertools import permutations
with tempfile.TemporaryDirectory() as t:
    d=Path(t);(d/'events.csv').write_text('case,seq,activity\nm,1,C\n')
    for labels in permutations('AB'):
        net=dict(id='alternatives',places=['s','t'],initial={'s':1},final={'t':1},costs=dict(sync=0,model=1,log=1,tau=0),transitions=[dict(id=str(i),label=l,pre={'s':1},post={'t':1}) for i,l in enumerate(labels)])
        (d/'net.json').write_text(json.dumps(net))
        cmd=['python3','-B','trace_align.py']
        subprocess.run(cmd+['align',str(d/'net.json'),str(d/'events.csv'),'-o',str(d/'report')],check=True,capture_output=True)
        item=json.loads((d/'report').read_text())['cases'][0]
        print(labels,'cost',item['cost'],'chosen',[(s['kind'],s['label']) for s in item['steps']])
        assert item['cost']==2
        subprocess.run(cmd+['verify',str(d/'net.json'),str(d/'events.csv'),str(d/'report')],check=True,capture_output=True)
