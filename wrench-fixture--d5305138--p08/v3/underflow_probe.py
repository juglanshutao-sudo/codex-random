"""Bounded owner reproduction of P08-OPS-V3-001; never writes review files."""
from datetime import datetime, timezone
from fractions import Fraction
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'v3/evidence/ops-v3-001'


def run(phase):
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    records = []
    for power in (100, 200, 300):
        raw = dict(schema_version=1, name=f'Tiny finite capacity {power}',
                   units=dict(position='m', force='N', moment='N*m'),
                   contacts=[dict(id='single', position=[0, 0], normal=[1, 0],
                                  mu=0, normal_cap=10.0**(-power))],
                   load_cases=[dict(id='zero', wrench=[0, 0, 0])])
        source = EVIDENCE / f'tiny-cap-{power}.json'
        source.write_text(json.dumps(raw, indent=2) + '\n')
        output = EVIDENCE / phase / f'tiny-cap-{power}'
        argv = [sys.executable, '-m', 'wrench_fixture', 'refine', str(source),
                '--budget', '1', '--tolerance', '0', '--no-render', '--out', str(output)]
        started = datetime.now(timezone.utc).isoformat()
        clock = time.perf_counter()
        process = subprocess.Popen(argv, cwd=ROOT, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True)
        timed_out = False
        try:
            stdout, stderr = process.communicate(timeout=4)
        except subprocess.TimeoutExpired:
            timed_out = True
            process.kill()
            stdout, stderr = process.communicate()
        item = dict(command=argv, cwd=str(ROOT), started_utc=started,
                    completed_utc=datetime.now(timezone.utc).isoformat(),
                    wall_seconds=time.perf_counter()-clock, exit_code=process.returncode,
                    killed_after_4s=timed_out, stdout=stdout, stderr=stderr,
                    capacity_n=raw['contacts'][0]['normal_cap'],
                    input_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
        if not timed_out and (output / 'certificate.json').exists():
            certificate = json.loads((output / 'certificate.json').read_text())
            replay = json.loads((output / 'replay.json').read_text())
            cap = Fraction.from_float(item['capacity_n'])
            display = Fraction.from_float(certificate['hausdorff_upper_n'])
            item['exact_gap_is_capacity_squared'] = Fraction(certificate['hausdorff_squared_upper_exact']) == cap**2
            item['display_is_exact_capacity'] = display == cap
            item['target_met'] = certificate['target_met']
            item['replay_passed'] = replay['passed']
        records.append(item)
        (EVIDENCE / f'{phase}-commands.json').write_text(json.dumps(records, indent=2)+'\n')
    summary = [{k: x[k] for k in ('capacity_n', 'exit_code', 'killed_after_4s', 'wall_seconds')}
               for x in records]
    (EVIDENCE / f'{phase}-summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2))
    if phase == 'green':
        assert all(x['exit_code'] == 3 and not x['killed_after_4s'] and
                   x['exact_gap_is_capacity_squared'] and x['display_is_exact_capacity'] and
                   not x['target_met'] and x['replay_passed'] for x in records), records


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', required=True, choices=('red', 'green'))
    run(parser.parse_args().phase)
