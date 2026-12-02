"""Mutation tests for inspection when only the saved report is available."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]

def main():
    source = json.loads((ROOT/'evidence/invitation.audit.json').read_bytes())
    cases = [('runs',0,'font','F999','font is unknown'),
             ('runs',0,'clusters',[0,9999],'clusters range'),
             ('runs',0,'font','F2','differs from cluster'),
             ('runs',1,'clusters',[22,23],'clusters range'),
             ('runs',0,'utf8',[0,123],'utf8 range'),
             ('clusters',1,'scalars',[2,3],'scalars range'),
             ('summary',None,'missing',10,'summary differs')]
    with TemporaryDirectory() as temp:
        path = Path(temp)/'change.json'
        for section, index, field, replacement, reason in cases:
            report = deepcopy(source)
            obj = report[section] if index is None else report[section][index]
            obj[field] = replacement
            path.write_text(json.dumps(report))
            result = subprocess.run([sys.executable,str(ROOT/'glyph_relay.py'),'inspect',str(path)],
                                    capture_output=True,text=True)
            assert (result.returncode,result.stdout)==(2,'') and reason in result.stderr, result
            print(f'{section}[{index}].{field} -> exit 2, {result.stderr.strip()}')
    result = subprocess.run([sys.executable,str(ROOT/'glyph_relay.py'),'inspect',
                             str(ROOT/'evidence/invitation.audit.json'),'--cluster','24'],
                            capture_output=True,text=True,check=True)
    assert 'U+0301' in result.stdout
    print('original report -> exit 0, cluster 24 retains its combining accent')

if __name__=='__main__':
    main()
