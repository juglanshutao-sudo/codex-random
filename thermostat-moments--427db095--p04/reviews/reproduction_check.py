"""Compare returned classifications and normalized moments with exact parameters."""
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as d:
    report = Path(d)/'report.json'
    for m,k,h in ((98,8,7),(75,12,5),(3,4,1)):
        subprocess.run([sys.executable,'-B','thermostat.py','--mass',str(m),'--stiffness',str(k),
                       '--dt',str(h),'--gamma','0.7','--kbt','2','--steps','20','--chains','4',
                       '--burn','100','--seed','443','--out',str(report)],check=True,
                       stdout=subprocess.DEVNULL)
        for row in json.loads(report.read_text())['cases']:
            r2 = Fraction(h*h*k, m)
            print(m,k,h,row['scheme'],'h²k/m',str(r2),'status',row['status'])
            if r2 < 4:
                ratio = 1-r2/4
                target = ratio if row['scheme'] == 'BAOAB' else 1/ratio
                predicted = row['ratio_prediction']
                assert abs(predicted[0]-1) < 1e-12 and abs(predicted[1]-float(target)) < 1e-12
                physical = row['chain_moments_q2_p2_qp']
                meanp = sum(r[1] for r in physical) / len(physical) / (2*m)
                assert abs(meanp-row['sample_normalized_q2_p2_qp'][1]) < 1e-12
                print('exact momentum ratio',str(target),'measured',meanp)
