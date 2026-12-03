"""Check R1 error channels and R2 negative/positive controls on the final CLI."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

runner=Path(sys.argv[1]).resolve()/'witness.py'
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'tight.svx'
    def run(lines):
        path.write_text('\n'.join(lines)+'\n')
        return subprocess.run([sys.executable,str(runner),str(path),'--format','json'],
                              text=True,capture_output=True)
    for row in ['b a 1_2 270 0','b a 1e1 270 0','b a １２ 270 0','K a 2 270 0']:
        r=run(['a k 2 90 0',row])
        assert r.returncode==2 and not r.stdout and '行 2' in r.stderr
    print('4/4 inputs rejected at line 2, empty stdout')
    r=run(['Aa bb +.15 23. 0','BB aa .15 203 0'])
    g=json.loads(r.stdout)['components'][0]
    assert r.returncode==0 and g['stations']==['aa','bb'] and g['status']=='below_threshold'
    print('valid signed fractional/trailing decimal and mixed case end-to-end OK')
    for offset in [0,.1]:
        rows=['a b 1.0 0 0',f'a b {1+offset} 0 0']
        for i in range(127):
            rows.extend([f'a z{i} 2 90 0']*2)
        g=json.loads(run(rows).stdout)['components'][0]
        flagged=[s['first_group_lines'] for s in g['systems'] if s['status']=='review']
        assert flagged==([[1,2]] if offset else [])
        print('offset',offset,'flagged local first_groups',flagged)
    p=subprocess.run([sys.executable,str(runner),str(runner.parent/'examples'/'junction.svx'),
                      '--format','json'],capture_output=True,text=True,check=True)
    g=json.loads(p.stdout)['components'][0]
    groups=[s['first_group_lines'] for s in g['systems'] if s['status']=='review']
    assert groups==[[3],[9,10,11]]
    print('junction first_groups',groups)
