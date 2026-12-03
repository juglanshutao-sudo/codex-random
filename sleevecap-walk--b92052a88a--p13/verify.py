"""Core acceptance, including a separate fine-chord cubic length oracle."""
from pathlib import Path
import math
import os
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout
def dense_length(seam):
    lengths = []
    start = seam['start']
    for edge in seam['edges']:
        end = edge['to']
        a, b = edge['c']
        prev = start
        length = 0.
        for step in range(1, 5001):
            t = step / 5000
            s = 1-t
            pt = [s**3*start[d]+3*s*s*t*a[d]+3*s*t*t*b[d]+t**3*end[d] for d in (0,1)]
            length += math.dist(prev, pt)
            prev = pt
        start = end
        lengths.append(length)
    return lengths
def main():
    print(run('node', 'verify-core.js').strip())
    assert json.loads(run('node','evidence/v0-probe.js')) == json.loads(Path('evidence/v0.json').read_text())
    with tempfile.TemporaryDirectory() as temp:
        sheet = Path(temp)/'print.svg'
        report=json.loads(run('node','cli.js','examples/tailored.json',str(sheet)))
        demo=json.loads(Path('examples/tailored.json').read_text())
        for shape,column in [('cap','capLength'),('arm','armLength')]:
            for row,ref in zip(report['sections'],dense_length(demo[shape]),strict=True):
                assert abs(row[column]-ref)<0.001,(row[column],ref)
        assert report==json.loads(Path('evidence/tailored-report.json').read_text())
        assert sheet.read_text()==Path('evidence/stitching-lines.svg').read_text()
        svg=ET.parse(sheet).getroot()
        width,height=map(float,svg.attrib['viewBox'].split()[2:])
        assert width==float(svg.attrib['width'][:-2]) and height==float(svg.attrib['height'][:-2])
        assert all(svg.attrib[k].endswith('mm') for k in ['width','height'])
        assert len(svg.findall(".//*[@data-seam]"))==2 and 'h50' in sheet.read_text()
        for demo in ['zero-total','round-sample']:
            print(demo,json.loads(run('node','cli.js','examples/'+demo+'.json'))['outOfRange'],'outside target')
        bad=subprocess.run(['node','cli.js',str(sheet)],capture_output=True)
        assert bad.returncode!=0
    print('8 dense-sampled cubic lengths within 0.001 mm; CLI, scale, persisted report verified.')
if __name__=='__main__':
    main()
