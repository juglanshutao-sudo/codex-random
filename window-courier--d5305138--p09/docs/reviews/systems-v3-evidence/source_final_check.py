"""Read-only final binding check for the four independently reviewed projects."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import datetime
import hashlib
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
FREEZE = 'e5d1f53f4497c15384729409c86830cf6f62b050'
EXPECTED = {
    'window-courier--d5305138--p09': '345a815d281d6c82681544c273e0416c0916c9bab8ccab66e68ac051d8f968f4',
    'borrow-lens--d5305138--p10': '8a207bf19f62859907a38a7948f522075de287a1ed9b63a75416dcb200b22b3b',
    'boundary-vault--d5305138--p11': '05d4fa15246998846917de8431d31f6d2223954e10b789334015f3a7dd6f34b1',
    'history-witness--d5305138--p12': 'fe03a035b7409c354c44ad326a4e97bd72e8fd1e772630c6d3202c56650487b3',
}


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def check(item):
    project, expected = item
    argv = [sys.executable, '-B', '_lab/batches/20261202-d5305138/source_manifest.py', FREEZE, project]
    start = stamp()
    result = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    manifest = json.loads(result.stdout)
    mismatches = []
    for row in manifest['files']:
        path = ROOT / project / row['path']
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
            mismatches.append(row['path'])
    response = {key: value for key, value in manifest.items() if key != 'files'}
    response.update(file_count=len(manifest['files']), expected_source_sha256=expected,
                    workspace_mismatches=mismatches, argv=argv, cwd=str(ROOT),
                    started_utc=start, finished_utc=stamp(), exit_code=result.returncode,
                    stdout_sha256=hashlib.sha256(result.stdout.encode()).hexdigest(),
                    stderr=result.stderr, source_matches=manifest['source_sha256'] == expected)
    assert response['source_matches'] and not mismatches, response
    return response


if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=4) as pool:
        checks = list(pool.map(check, EXPECTED.items()))
    value = {'reviewer': '/root/review_systems', 'implementation_participation': False,
             'checked_commit': FREEZE, 'all_matched': True, 'projects': checks,
             'scope': 'Only source bindings for P10/P11/P12; their accepted final mechanisms were not retested.'}
    (HERE / 'four-project-final-binding.json').write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps(value, indent=2))
