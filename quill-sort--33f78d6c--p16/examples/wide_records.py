"""Linux/GNU sort oracle and RSS measurements on a 51 MiB wide-record stream."""
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

CLI = Path(__file__).resolve().parents[1] / 'quill_sort.py'
MEASURE = """
import json, resource, runpy, sys
sys.argv = sys.argv[1:]
try:
    runpy.run_path(sys.argv[0], run_name='__main__')
finally:
    print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, file=sys.stderr)
"""


def generate(work):
    rng = random.Random(761)
    largest = 0
    with (work/'input').open('wb') as src, (work/'keyed').open('wb') as keyed:
        for i in range(16384):
            tier = rng.randrange(-4, 5)
            event = dict(tier=tier, arrival=i, account=f'商户-{i % 79}',
                         audit_detail='line item verified. ' * rng.randint(110, 210))
            row = (json.dumps(event, ensure_ascii=False) + '\n').encode()
            largest = max(largest, len(row))
            src.write(row)
            keyed.write(str(tier).encode() + b'\t' + row)
    return largest


def compare(work):
    largest = generate(work)
    version = subprocess.check_output(['sort', '--version'], text=True).splitlines()[0]
    command = ['sort', '--stable', '-t', '\t', '-k1,1n', '-S', '1M', '-T', str(work),
               str(work/'keyed'), '-o', str(work/'oracle')]
    subprocess.run(command, check=True, env=dict(os.environ, LC_ALL='C'))
    reference = hashlib.sha256()
    with (work/'oracle').open('rb') as expected:
        for line in expected:
            reference.update(line.split(b'\t', 1)[1])
    results = {}
    for width in (3, 16):
        budget = width * largest
        cli_args = [str(CLI), str(work/'input'), str(work/'output'), '--key', 'tier', '--type', 'integer',
                    '--run-bytes', '1048576', '--fan-in', '16', '--merge-bytes', str(budget),
                    '--temp-dir', str(work)]
        proc = subprocess.run([sys.executable, '-B', '-c', MEASURE, *cli_args], check=True,
                              capture_output=True, text=True)
        actual = hashlib.sha256()
        with (work/'output').open('rb') as out:
            for block in iter(lambda: out.read(65536), b''):
                actual.update(block)
        assert actual.digest() == reference.digest()
        metrics = json.loads(proc.stdout)
        assert metrics['peak_merge_head_bytes'] <= budget
        results[str(width)] = dict(merge_bytes=budget, peak_rss_kib=int(proc.stderr), metrics=metrics)
    return dict(seed=761, oracle=version, source_size=(work/'input').stat().st_size,
                both_match_oracle=True, sha256=reference.hexdigest(), requested_fan_in=16, results=results)


if __name__ == '__main__':
    if not sys.platform.startswith('linux'):
        sys.exit('This benchmark reports Linux ru_maxrss in KiB; run it on Linux with GNU sort.')
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(compare(Path(folder)), indent=2))
