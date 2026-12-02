"""Offline reproducibility entry. Requires Python 3.9+ and Node 18+."""
from pathlib import Path
import json
import struct
import subprocess
import sys

root=Path(__file__).resolve().parent
def main():
    subprocess.run(['node','check-field.js'],cwd=root,check=True)
    pilot=subprocess.check_output([sys.executable,'evidence/v0/probe.py'],cwd=root)
    expected=json.loads((root/'evidence/v0/result.json').read_text())
    observed=json.loads(pilot)
    for key in ('first','second'):
        for wall in ('wall','unblocked'):
            if (observed[key][wall]['active_cells']!=expected[key][wall]['active_cells'] or
                abs(observed[key][wall]['right_max']-expected[key][wall]['right_max'])>=1e-10):
                raise ValueError(f'pilot mismatch: {key} {wall}')
    for path,size in [('desktop.png',(1360,954)),('mobile.png',(390,1163)),('desktop-edited.png',(1120,720))]:
        raw=(root/'evidence/ui'/path).read_bytes()
        if raw[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError(path)
        actual=struct.unpack('>II',raw[16:24])
        if actual[0]!=size[0] or (actual[1]<800 if 'edited' not in path else actual[1]!=size[1]):
            raise ValueError(f'{path}: {actual}')
        print(path,actual)
if __name__=='__main__':main()
