"""Optional second reader for the published group fixture: pds4_tools==1.4."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
import pds4_tools

base = Path(__file__).resolve().parents[1]
label = base/'fixtures/test_group_fields.xml'
tables = pds4_tools.pds4_read(str(label), no_scale=True, quiet=True)
print('pds4_tools', pds4_tools.__version__, '| numpy', np.__version__)
with TemporaryDirectory() as temp:
    for i, paths in enumerate([['g1/g1/f1','g1/g1/f2'], ['g1/f1','g1/g1/f1','g1/g1/f2']]):
        for j, path in enumerate(paths):
            dest = Path(temp)/f't{i}-f{j}'
            args = ['--allow-count-mismatch'] if i == 0 else []
            subprocess.run([sys.executable,str(base/'fieldcut.py'),'extract',str(label),'--table',tables[i].id,
                            '--records','*','--field',path,'--out',str(dest),*args],capture_output=True,check=True)
            published = np.asarray(tables[i].field(j))
            samples = json.loads((dest/'evidence.json').read_text())['samples']
            assert len(samples) == published.size
            for sample in samples:
                indices = tuple(v-1 for v in [sample['record'], *sample['groups']])
                assert sample['value'] == published[indices]
            print(tables[i].id, path, published.shape, len(samples), 'values match')
