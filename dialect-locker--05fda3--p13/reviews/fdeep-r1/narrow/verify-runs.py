"""Run both independent routes against the supplied project and save all browser output."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('project',type=Path)
parser.add_argument('output',type=Path)
args = parser.parse_args()
def route(name, actions):
    out = args.output / name
    out.mkdir(exist_ok=True,parents=True)
    with (out / 'driver.log').open('w') as log:
        subprocess.run([sys.executable, str(root/'replay.py'), str(args.project.resolve()), str(out), '--actions', str(root/actions)], stdout=log,stderr=log,check=True)
with ThreadPoolExecutor(max_workers=2) as pool:
    runs=[pool.submit(route,'north','first-actions.txt'),pool.submit(route,'full','actions.txt')]
    for job in runs:job.result()
