"""Replay one frozen project and write its transcript. Files extracted from commit blobs are temporary."""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
BASE = '3ed95dd6ff5fbd7c046d0afeb12586e3b54c3364'
PROJECT = {'P01':'stop-count', 'P02':'pairflip-ledger', 'P03':'count-canopy', 'P04':'period-braid'}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('id', choices=PROJECT)
parser.add_argument('--revision', default=BASE)
args = parser.parse_args()
pid = args.id
name = PROJECT[pid]+'--4870ed28--'+pid.lower()
def sha(blob):
    return hashlib.sha256(blob).hexdigest()

with tempfile.TemporaryDirectory(dir=HERE, prefix='.final-') as work:
    folder = Path(work)
    tree_command = ['git', 'ls-tree', '-rz', args.revision, '--', name]
    offline = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
    tree = subprocess.check_output(tree_command, cwd=REPO, env=offline)
    for record in tree.rstrip(b'\x00').split(b'\x00'):
        meta, filename = record.split(b'\t', 1)
        mode, kind, object_id = meta.split()
        assert kind == b'blob' and mode in (b'100644', b'100755')
        payload = subprocess.check_output(['git', 'cat-file', 'blob', object_id], cwd=REPO, env=offline)
        assert hashlib.sha1(b'blob '+str(len(payload)).encode()+b'\x00'+payload).hexdigest()==object_id.decode()
        dest = folder/filename.decode()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(payload)
        dest.chmod(int(mode, 8) & 0o777)
    source = folder/name
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=work,
               OPENBLAS_NUM_THREADS='1', XDG_CACHE_HOME=str(folder/'cache'), MPLCONFIGDIR=str(folder/'mpl-cache'))
    report = []
    def line(message):
        report.append(message)
        print(message, flush=True)
    line(f'{pid} | source {args.revision} | project {name}')
    line(f'{platform.python_implementation()} {platform.python_version()} | {platform.machine()}')
    line('$ '+shlex.join(tree_command)+' | tree listing sha256 '+sha(tree))
    line(f'All {tree.count(bytes([0]))} frozen blobs materialized by git cat-file and independently checked against their Git blob IDs.')
    def run(command, capture=False, expected=0):
        command = [sys.executable, '-B', *command]
        r = subprocess.run(command, cwd=source, env=env, capture_output=True)
        line('$ '+shlex.join(command).replace(str(sys.executable),'python3').replace(work,'<temporary>').replace(str(HERE)+'/','<review>/'))
        if not capture and r.stdout:
            line(r.stdout.decode().strip().replace(work,'<temporary>'))
        if r.stderr:
            line(r.stderr.decode().strip().replace(work,'<temporary>'))
        line(f'exit {r.returncode}')
        if r.returncode != expected:
            raise RuntimeError('unexpected status')
        return r.stdout
    def same(blob, other, reference=None):
        if reference is None:
            reference = (source/other).read_bytes()
        line(f'{other}: generated_sha256={sha(blob)} baseline_sha256={sha(reference)} bytes={len(blob)}')
        if reference != blob:
            raise AssertionError(other)
    def result_files(relative_dir, filenames):
        for item in filenames:
            same((source/'reproduced'/item).read_bytes(), Path(relative_dir)/item)
    try:
        if pid=='P01':
            run(['-m','unittest','discover','-s','tests','-v'])
            same(run(['run.py','case','capped','--r','1','--cap','2','--p','.5','--states'],True),'data/example.json')
            run(['run.py','study','--out','reproduced'])
            result_files('data',['summary.csv','states.csv.gz','matched.csv','matched-states.csv.gz'])
            same(run(['run.py','case','capped','--r','3','--cap','12','--p','.5','--match-cost'],True),'data/matched-example.json')
            baseline_plot = (source/'docs/coverage-risk.png').read_bytes()
            (source/'docs/coverage-risk.png').unlink()
            run(['docs/plot_results.py'])
            same((source/'docs/coverage-risk.png').read_bytes(),'docs/coverage-risk.png',baseline_plot)
        elif pid=='P02':
            run(['-m','unittest','discover','-s','tests','-v'])
            same(run(['run.py','inspect','examples/observation.json','--alpha','1/20'],True),'evidence/demo.json')
            run(['run.py','study','reproduced'])
            result_files('evidence',['distribution.csv','risk.csv'])
            same(run(['tests/v0_witness.py'],True),'evidence/v0.json')
            run(['tests/scipy_oracle.py'])
            run(['run.py','matchings','reproduced'])
            result_files('evidence',['matching-scores.csv','matching-marginals.csv','matching-structures.csv'])
        elif pid=='P03':
            run(['-m','unittest','discover','-s','tests','-v'])
            run(['run.py','demo'])
            run(['run.py','experiment','--output','reproduced'])
            committed = sorted(p.name for p in (source/'evidence/registered').iterdir())
            assert committed == sorted(p.name for p in (source/'reproduced').iterdir())
            result_files('evidence/registered',committed)
            ext = Path('evidence/extension')
            pairs = [
                (['extension.py','witness'], 'double-enumeration.csv'),
                (['extension.py','odds'], 'rank-chances.csv'),
                (['run.py','compare','examples/near_tie.csv','--depth','51','--fraction'], 'v2_near_tie.csv'),
                (['run.py','curve','examples/two_crossings.csv','--fraction'], 'two-crossings.csv'),
            ]
            for cmd, filename in pairs:
                same(run(cmd,True), ext/filename)
            (source/'scale-new.csv').write_bytes(run(['extension.py','scale']))
            chart = source/ext/'comparison.png'
            old = chart.read_bytes()
            chart.unlink()
            run([str(ext/'plot.py'),'--font','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'])
            line('P03 rendered figure: generated SHA256 '+sha(chart.read_bytes())+' archived SHA256 '+sha(old)+'; equality '+str(chart.read_bytes()==old))
        else:
            run(['-m','unittest','discover','-v'])
            same(run(['run.py','schedule','--treatments','5','--design','williams'],True),'examples/williams5.json')
            same(run(['examples/check_complete.py'],True),'evidence/v0.csv')
            run(['run.py','study','--out','reproduced'])
            committed = sorted(p.name for p in (source/'evidence/study').iterdir())
            assert committed == sorted(p.name for p in (source/'reproduced').iterdir())
            result_files('evidence/study',committed)
            run(['run.py','paired','--estimates','reproduced/estimates.csv','--out','paired'])
            run(['run.py','sensitivity','--out','sensitivity'])
            for group in ('paired','sensitivity'):
                names=sorted(p.name for p in (source/group).iterdir())
                assert names==sorted(p.name for p in (source/'evidence'/group).iterdir())
                for n in names:
                    same((source/group/n).read_bytes(),Path('evidence')/group/n)
        if pid in ('P03','P04'):
            run([str(HERE/(pid+'_oracle.py'))])
        run([str(HERE/'final_checks.py'),pid])
    finally:
        (HERE/(pid+'-final.log')).write_text('\n'.join(report)+'\n')
