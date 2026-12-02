"""Replay a real PNG delivery, use FFmpeg as decoder and independently check pixel order."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FRAMEHOLD = HERE / 'framehold.py'
PATTERN = 'sh014_v03.beauty.%04d.png'
SAMPLE = HERE / 'examples' / 'shot014'


def run(args, status=0):
    process = subprocess.run([str(i) for i in args], text=True, capture_output=True)
    if process.returncode != status:
        raise RuntimeError(f'{args[0]} returned {process.returncode}: {process.stderr}')
    return process.stdout


def check(actual, expected):
    if actual != expected:
        raise ValueError(f'{actual!r} != {expected!r}')


def call(*args, status=0):
    return run([sys.executable, '-B', FRAMEHOLD, *args], status)


def ffhash(path, start, single=False):
    options = ['-pattern_type','none'] if single else ['-start_number', str(start)]
    report = run(['ffmpeg','-hide_banner','-loglevel','error','-f','image2', *options,
                  '-i',path,'-pix_fmt','rgb24','-f','framemd5','-'])
    return [line.split(',')[-1].strip() for line in report.splitlines() if not line.startswith('#')]


def snapshot(folder):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.iterdir())}


def main():
    print(sys.version.splitlines()[0])
    print(run(['ffmpeg','-version']).splitlines()[0])
    with tempfile.TemporaryDirectory() as directory:
        old = Path.cwd()
        try:
            os.chdir(directory)
            shutil.copytree(SAMPLE,'shot014')
            before = snapshot(Path('shot014'))
            print(call('audit','shot014',PATTERN,'1001:1008',status=3).strip())
            print(call('plan','shot014',PATTERN,'1001:1008','plan.json','--hold',
                       '--map','1003=1004').strip())
            print(call('apply','plan.json','shot014','handoff').strip())
            print(call('verify','handoff').strip())
            plan = json.loads(Path('plan.json').read_text())
            check(plan, json.loads((HERE/'examples/plan.json').read_text()))
            real = {n: ffhash(Path('shot014')/(PATTERN % n),n,True)[0]
                    for n in (1001,1004,1007,1008)}
            # Written from the editorial decision, independent of the plan.
            donors = [1001,1001,1004,1004,1004,1004,1007,1008]
            timeline = ffhash(Path('handoff/frames')/PATTERN,1001)
            check(timeline, [real[n] for n in donors])
            print('FFmpeg image2 已解码 RGB24 并核实 8 个时间位置')
            for n, (donor, pixel_md5) in enumerate(zip(donors,timeline),1001):
                print(f'{n} <- {donor}  RGB24 md5={pixel_md5}')
            check(before, snapshot(Path('shot014')))
            run([sys.executable,'-B',HERE/'examples/make_shot.py','returned','1002'])
            shutil.copy('returned'+'/'+(PATTERN % 1002),'shot014')
            result = call('reconcile','handoff','shot014','--json',status=3)
            check(json.loads(result), {'recovered': [[1002,1002]],
                  'still_missing': [[1003,1003],[1005,1006]], 'changed_originals': [],
                  'lost_originals': [], 'affected_outputs': [[1002,1002]]})
            print(result.strip())
            call('apply','plan.json','shot014','stale',status=2)
            check(Path('stale').exists(),False)
            print('原计划已拒绝新增原图，未发布过时交付包')
        finally:
            os.chdir(old)


if __name__ == '__main__':
    main()
