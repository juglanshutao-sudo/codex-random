"""Check the complete SS004B excerpt using its whitespace fields and the CLI."""
import csv
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'samples/CA667-SS004B.rwl'
records=source.read_text().splitlines()[3:]
expected={}
for i,line in enumerate(records):
    core, year, *ticks=line.split()
    assert core=='SS004B'
    if i==len(records)-1:
        assert ticks.pop()=='-9999'
    for offset,tick in enumerate(ticks):
        key=int(year)+offset
        assert key not in expected
        expected[key]=Decimal(tick)/1000
with tempfile.TemporaryDirectory() as folder:
    work=Path(folder)
    def cli(*args):
        subprocess.run([sys.executable,str(ROOT/'decade_strip.py'),*map(str,args)],check=True)
    cli('unpack',source,work/'archive','--header-lines',3,'--year-layout','bce')
    cli('pack',work/'archive',work/'again.rwl')
    cli('verify',work/'archive',work/'again.rwl')
    cli('unpack',work/'again.rwl',work/'reopen','--header-lines',3,'--year-layout','bce')
    for bundle in ('archive','reopen'):
        with (work/bundle/'observations.csv').open() as f:
            rows=list(csv.DictReader(f))
        assert all(r['series']=='SS004B' for r in rows)
        assert {int(r['year']):Decimal(r['width_mm']) for r in rows}==expected
    print(f'{len(expected)} calendar-numbered widths agree, {min(expected)} to {max(expected)}; '
          f'first {expected[min(expected)]} mm, last {expected[max(expected)]} mm.')
