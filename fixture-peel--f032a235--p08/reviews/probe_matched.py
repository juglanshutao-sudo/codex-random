"""Usage: python probe_matched.py /path/to/archived/project. No project imports."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

project = Path(sys.argv[1]).resolve()
a, b = .22, .03
# Touchstone order 11,21,12,22.
goal = [(.313, 2.3386899135982996e-10, .2751, .279),
        (.3, 0, .2, -.2),
        (.313, 2.3386899135982996e-10, .00000002, .279)]
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    def save(name, rows):
        path = root / (name + '.s2p')
        with path.open('w') as f:
            print('# Hz S RI R 50', file=f)
            for freq, row in enumerate(rows, 1):
                print(freq, ' '.join(f'{s:.17g} 0' for s in row), file=f)
        return path
    factors = (a*a, a*b, a*b, b*b)
    m = save('measured', [[v*f for v, f in zip(row, factors)] for row in goal])
    left = save('left', [(0,a,a,0)] * len(goal))
    right = save('right', [(0,b,b,0)] * len(goal))
    result = root/'result'
    proc = subprocess.run([sys.executable, str(project/'fixture_peel.py'), str(m), str(left),
                           str(right),'--left-outer','1','--right-outer','2','--out',str(result)])
    print('exit', proc.returncode)
    with (result/'quality.csv').open() as f:
        for row in csv.DictReader(f):
            print(row['frequency_hz'], row['status'], row.get('reason',''))
    for path in result.glob('*.s2p'):
        for line in path.read_text().splitlines():
            if not line.lstrip().startswith(('!', '#')) and line.strip():
                terms = [float(x) for x in line.split()]
                values = [complex(x,y) for x,y in zip(terms[1::2], terms[2::2])]
                print('Hz',terms[0], 'max DUT error', max(abs(x-y) for x,y in zip(values, goal[int(terms[0])-1])))
