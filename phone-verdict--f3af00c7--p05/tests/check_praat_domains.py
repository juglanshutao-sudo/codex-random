"""Check Praat itself preserves both domains and rejects no valid nested tier."""
from pathlib import Path
import tempfile
import parselmouth
from parselmouth.praat import call
from test_domains import ROOT, compare, grid_text

with tempfile.TemporaryDirectory() as temp:
    d=Path(temp)
    r,c=d/'r.TextGrid',d/'c.TextGrid'
    r.write_text(grid_text())
    c.write_text(grid_text().replace('1.5 ','1.6 '))
    out=d/'nested'
    assert compare(r,c,out).returncode==0
    exported=parselmouth.read(str(out/'review.TextGrid'))
    original=parselmouth.read(str(r))
    assert (exported.xmin,exported.xmax)==(original.xmin,original.xmax)==(1,2)
    assert call(exported,'Get start time of interval',1,1)==1.25
    assert call(exported,'Get end time of interval',2,2)==1.75
    assert call(exported,'Get time of point',3,1)==1.5
    print(f'Praat {parselmouth.PRAAT_VERSION}. Global [1, 2]; interval-tier endpoints [1.25, 1.75]; point at 1.5.')
    source=(ROOT/'examples/candidate.TextGrid').read_text()
    c.write_text(source.replace('0.827875','0.5',1))
    assert parselmouth.read(str(c)).xmax==.5
    recover=d/'retry'
    result=compare(c,c,recover)
    assert result.returncode==2 and not recover.exists()
    print(result.stderr.strip())
    c.write_text(source)
    assert compare(c,c,recover).returncode==0
    restored=parselmouth.read(str(recover/'review.TextGrid'))
    assert restored.xmax==.827875 and call(restored,'Get number of points',3)==0
    print(f'Corrected source retried at same output. Praat xmax={restored.xmax}; review points=0.')
