"""Replay project acceptance from each reviewed Git commit in a private directory."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import io
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def replay(job):
    record, log_directory = job
    slot, sha, folder = (record[name] for name in ('slot', 'code_commit', 'path'))
    python = os.environ.get('P05_PYTHON', sys.executable) if slot == 'P05' else sys.executable
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
    started = time.monotonic()
    with tempfile.TemporaryDirectory() as scratch:
        data = subprocess.check_output(['git','archive',sha,'--',folder], cwd=ROOT)
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            archive.extractall(scratch, filter='data')
        cwd = Path(scratch, folder)
        commands = [['verify.py']]
        if slot == 'P05' and os.environ.get('P05_M67'):
            commands[0].extend(['--m67', str(Path(os.environ['P05_M67']).resolve())])
        if slot in ('P13','P16'):
            commands.append(['verify_print.py'])
        if slot == 'P04':
            commands.append(['stress_audit.py'])
        if slot == 'P15':
            commands.extend([['verify_challenges.py'],['revision_checks.py','--output',scratch+'/regressions'],
                             ['browser_journey.py','--output',scratch+'/campaign']])
        lines = [f'{slot}  {record["title"]}',f'Git commit {sha}', '']
        for command in commands:
            label = shlex.join(['python','-B',*command]).replace(scratch,'$TMPDIR')
            if slot == 'P05' and os.environ.get('P05_M67'):
                label = label.replace(str(Path(os.environ['P05_M67']).resolve()),'$P05_M67')
            lines.append('$ '+label)
            result = subprocess.run([python,'-B',*command],cwd=cwd,env=env,text=True,
                                    stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            output = result.stdout.replace(scratch,'$TMPDIR')
            if slot == 'P05' and os.environ.get('P05_M67'):
                output = output.replace(str(Path(os.environ['P05_M67']).resolve()),'$P05_M67')
            lines.extend([output.rstrip(), f'exit {result.returncode}', ''])
            if result.returncode:
                (log_directory/f'{slot}.txt').write_text('\n'.join(lines))
                raise RuntimeError(f'{slot}: see {log_directory}/{slot}.txt')
    (log_directory/f'{slot}.txt').write_text('\n'.join(lines))
    return {'slot':slot,'source_commit':sha,'commands':len(commands),'exit':0,
            'elapsed_seconds':round(time.monotonic()-started, 2)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--logs', type=Path, required=True, help='new directory for raw outputs and summary')
    cli.add_argument('--jobs',type=int,default=2,choices=range(1,7))
    args = cli.parse_args()
    records = []
    for path in sorted(ROOT.glob('*/project.json')):
        item = json.loads(path.read_text())
        if item.get('batch_id') == HERE.name:
            records.append(item)
    if len(records) != 16:
        raise SystemExit('expected sixteen accepted records in the checkout')
    args.logs.mkdir(parents=True,exist_ok=False)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = sorted(pool.map(replay, ((r,args.logs) for r in records)), key=lambda r:r['slot'])
    (args.logs/'summary.json').write_text(json.dumps(results,indent=2)+'\n')
    print(f'{len(results)} accepted versions replayed; {sum(r["commands"] for r in results)} commands passed.')


if __name__ == '__main__':
    main()
