"""Recreate deterministic evidence and compare it byte for byte without overwriting it."""
import gzip
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/'evidence'


def run(args):
    p = subprocess.run([sys.executable,'-B',*args],cwd=ROOT,check=True,capture_output=True)
    return p.stdout,p.stderr


def compare(path, actual):
    if (EVIDENCE/path).read_bytes() != actual:
        raise RuntimeError(f'mismatch: {path}')
    print(f'OK  {path}')


def main():
    for target, command in [
        ('v0.json',['research/v0.py']),
        ('two_districts.json',['margin_witness.py','examples/two_districts.csv','--json']),
        ('release.json',['margin_witness.py','examples/release.csv','--merge','examples/release_map.csv','--json']),
        ('v2/v1-weight-flip.json',['margin_witness.py','examples/weight_flip.csv','--merge','examples/weight_flip_map.csv','--json']),
        ('v2/weight-flip.json',['margin_witness.py','examples/weight_flip.csv','--merge','examples/weight_flip_map.csv','--weights','--target=7/65','--json']),
        ('v2/weight-flip-pooled.json',['margin_witness.py','examples/weight_flip.csv','--weights','--target=-47/65','--json']),
        ('v2/skip-zero.json',['margin_witness.py','examples/skip_zero.csv','--merge','examples/skip_zero_map.csv','--weights','--target=0','--json']),
        ('v2/individual-oracle.json',['research/verify_v2.py']),
        ('v3/decision-k2.json',['margin_witness.py','examples/decision.csv','--plan','2','--weights','--target=1/12','--json']),
        ('v3/decision-k1.json',['margin_witness.py','examples/decision.csv','--plan','1','--weights','--target=0','--json']),
    ]:
        compare(target,run(command)[0])
    out,err = run(['research/verify_plans.py'])
    compare('v3/all-example-partitions.csv',out)
    compare('v3/enumeration.txt',err)
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        generated = Path(temp)/'census.gz'
        out,_ = run(['research/census.py','--records',str(generated)])
        compare('census.csv',out)
        # Compare records, permitting different gzip encoders across Python versions.
        if gzip.decompress(generated.read_bytes()) != gzip.decompress((EVIDENCE/'census-cases.csv.gz').read_bytes()):
            raise RuntimeError('mismatch: census-cases.csv.gz records')
        print('OK  census-cases.csv.gz (all decompressed records)')
    for suite in ('test_cli.py','test_releases.py'):
        _,err = run([f'research/{suite}'])
        sys.stdout.write(err.decode())


if __name__=='__main__':
    main()
