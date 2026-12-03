"""Validate exposed witnesses with independent chord widths in Decimal arithmetic."""
import json
from decimal import Decimal as D, getcontext
from pathlib import Path
import subprocess
import sys
import tempfile

getcontext().prec = 60
root = Path(sys.argv[1])

def first_bin(p, radii, threshold, cut):
    def chord(r, x):
        return max(D(0),r*r-x*x).sqrt()
    visible = sum(v*chord(r,threshold) for v,r in zip(p,radii))
    return sum(v*(chord(r,threshold)-chord(r,cut)) for v,r in zip(p,radii))/visible

with tempfile.TemporaryDirectory() as folder:
    data = Path(folder)/'circles.csv'
    for radii, edges, sample in [('1,10000','0.999999999999,1,10000','10000'),
                                 ('1,2','0,0.0001,2','2'),('1,3','0,1.5,3','2')]:
        data.write_text('section_radius\n'+(sample+'\n')*2)
        cmd = [sys.executable,'-B',str(root/'sections.py'),str(data),'--radii',radii,'--edges',edges]
        run = subprocess.run(cmd,capture_output=True,text=True)
        print('radii,edges,sample,returncode:',radii,edges,sample,run.returncode)
        if run.returncode:
            print(run.stderr.strip()); continue
        result = json.loads(run.stdout)
        ref = result['methods']['corrected']['number_fractions']
        limits = result['same_prediction_ranges'][0]
        def probability(population):
            return first_bin([D(str(x)) for x in population],list(map(D,radii.split(','))),
                             *list(map(D,edges.split(',')))[:2])
        refprob = probability(ref)
        print('corrected:',ref,'range0:',[limits['min'],limits['max']],
              'contains fitted p0:',limits['min']-1e-10 <= ref[0] <= limits['max']+1e-10)
        for key in ['min_population','max_population']:
            p = limits[key]
            print(key,p,'independent first-bin probability',float(probability(p)),
                  'prediction TV',float(abs(probability(p)-refprob)))
