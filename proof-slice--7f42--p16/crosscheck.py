"""Compare independently generated exports and corruption cases with upstream viprchk."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
UPSTREAM = '99eec197a49b2bd9ad33c1f4c7afabe93caa6511'


def call(command):
    result = subprocess.run(list(map(str, command)), capture_output=True, text=True, timeout=30)
    return result.returncode, result.stdout + result.stderr


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('viprchk', type=Path)
    p.add_argument('upstream_examples', type=Path)
    args = p.parse_args()
    checker = args.viprchk.resolve()
    records = []
    def check(path, expected, compare=True):
        local, text = call([sys.executable, ROOT/'proofslice.py','audit',path])
        rec = dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                   expected=expected,local_exit=local,local=json.loads(text))
        if compare:
            code, out = call([checker,path])
            ok = code == 0 and 'Successfully verified' in out
            rec.update(reference_exit=code,reference_verified=ok,reference_log=out.splitlines())
        else:
            ok = False
        records.append(rec)
        if local != expected or (compare and ok != (expected == 0)):
            raise RuntimeError(rec)
    with tempfile.TemporaryDirectory() as directory:
        work=Path(directory)
        for source,target in [('two-shifts','combined'),('empty-window','impossible'),
                              ('empty-window','wholehigh')]:
            path=ROOT/'examples'/f'{source}.vipr'
            check(path,0)
            out=work/f'{source}_{target}.vipr'
            code,log=call([sys.executable,ROOT/'proofslice.py','slice',path,target,'-o',out])
            if code:
                raise RuntimeError(log)
            check(out,0)
        for name in ['cg','ip','infeasbb','paper_eg3','IPCO_eg3']:
            path=args.upstream_examples/f'{name}.vipr'
            check(path,0)
            out=work/f'{name}_slice.vipr'
            code,log=call([sys.executable,ROOT/'proofslice.py','slice',path,'@last','-o',out])
            if code:
                raise RuntimeError(log)
            check(out,0)
        branch=(ROOT/'examples/two-shifts.vipr').read_text()
        named=work/'percent-names.vipr'
        named.write_text(branch.replace('shift cost\n','shift hazard%rate\n')
                         .replace('combined G','basis%a G'))
        check(named,0)
        named_slice=work/'percent-names-slice.vipr'
        code,log=call([sys.executable,ROOT/'proofslice.py','slice',named,'basis%a','-o',named_slice])
        if code:
            raise RuntimeError(log)
        exported=named_slice.read_bytes()
        if b'shift hazard%rate\n' not in exported or b'\nbasis%a G ' not in exported:
            raise RuntimeError('export lost a percent-bearing identifier')
        check(named_slice,0)
        annotated=work/'annotated-rows.vipr'
        annotated.write_text(('% additional header\n' + branch)
                             .replace('early G','% note on model row\nearly G')
                             .replace('left L','% note on derivation\nleft L')
                             .replace('{ asm } -1\n','{ asm } -1 % vipr id\n'))
        check(annotated,0)
        misplaced=work/'misplaced-comment.vipr'
        misplaced.write_text(branch.replace('INT 1\n','% arbitrary\nINT 1\n'))
        check(misplaced,2)
        window=(ROOT/'examples/empty-window.vipr').read_text()
        for name,source,old,new in [
            ('reversed',window,'wholehigh L 0','wholehigh G 0'),
            ('coefficient',window,'4 -1','4 -2'),
            ('missing-branch',branch,'uns 6 4 8 5','uns 6 4 6 4')]:
            assert source.count(old)==1
            path=work/f'{name}.vipr'
            path.write_text(source.replace(old,new))
            check(path,2)
        for kind in ('weak','incomplete'):
            check(args.upstream_examples/f'paper_eg3_{kind}.vipr',3,False)
    print(json.dumps(dict(python=platform.python_version(), upstream_tested=UPSTREAM,
        checker_sha256=hashlib.sha256(checker.read_bytes()).hexdigest(),cases=records),indent=2))


if __name__=='__main__':
    main()
