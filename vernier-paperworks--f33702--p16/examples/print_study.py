"""Reproduce the classroom gauge sensitivity table. Inputs are simulated, in millimetres."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    result = subprocess.run([sys.executable, '-B', str(ROOT/'vernier.py'), *map(str,args)],
                            text=True, capture_output=True, check=True)
    return result.stdout


def main():
    writer = csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['direction','gauges','main_measured_mm','slider_measured_mm',
                     'gauge_error_mm','lower_physical_mm','upper_physical_mm','feasible'])
    with tempfile.TemporaryDirectory() as folder:
        for direction, second_indices in [('direct',(9,10)),('retrograde',(-3,-4))]:
            session = Path(folder)/(direction+'.json')
            run('new',session,'--direction',direction,'--at','18.25','--tolerance','0.25')
            for fixed, moving, error in [('50',None,'0'),('49',None,'0'),('51',None,'0'),
                                         ('50',None,'0.1'),('50','49.5','0'),('50','50.5','0'),
                                         ('50','50.5','0.1'),('50','50','0.1')]:
                marks = ['--mark',f'6:{second_indices[0]}','--mark',f'7:{second_indices[1]}']
                flags = ['--slider-gauge',moving] if moving else []
                result = json.loads(run('calibrate',session,'--main-gauge',fixed,
                                        '--gauge-error',error,*flags,*marks))
                interval = result['interval_mm']
                writer.writerow([direction,result['model'],fixed,moving,error,
                                 *(interval if interval else ('','')),bool(interval)])


if __name__ == '__main__':
    main()
