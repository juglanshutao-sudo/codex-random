"""Check the iid requirement with uniform marginals and within-section dependence."""
from random import Random
from math import isclose
from pathlib import Path
import json
import subprocess
import sys
import tempfile

n, sections, small = 8, 100000, 0.00025
q = 0.05 ** (1/n)
generator = Random(91731)
clustered = iid = 0
max_witness = None
for i in range(sections):
    # A randomly selected individual is uniform. Shared origin couples all eight.
    source = (i+0.5)/sections
    heights = [80*((source+j*small) % 1.0) for j in range(n)]
    clustered += max(heights)/80 >= q
    iid += max(generator.random() for _ in range(n)) >= q
    if i == 25000:
        max_witness = heights
assert 0.30 < clustered/sections < 0.32 and 0.945 < iid/sections < 0.955
with tempfile.TemporaryDirectory() as tmp:
    effort, fossils = Path(tmp)/'effort.csv', Path(tmp)/'fossils.csv'
    effort.write_text('lower_m,upper_m,effort_per_m\n0,120,1\n')
    fossils.write_text('height_m\n'+''.join(f'{h}\n' for h in max_witness))
    data=json.loads(subprocess.check_output([sys.executable,'lastbed.py',str(effort),str(fossils)]))
    calculated = max(max_witness)/q
    assert all(isclose(v['to_m'],calculated) for v in data['upper'].values()) and calculated < 80
print('sections',sections,'n',n,'true upper endpoint',80)
print('iid coverage',iid/sections,'clustered coverage',clustered/sections)
print('CLI witness', 'highest',max(max_witness),'both upper bounds',calculated)
