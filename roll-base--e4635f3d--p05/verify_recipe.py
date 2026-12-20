"""Exercise repair and cross-process reopening of both shipped and current locks."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


PROJECT = Path(__file__).resolve().parent


def run(*args, error=None):
    result = subprocess.run([sys.executable, '-B', str(PROJECT/'rollbase.py'), *map(str,args)],
                            capture_output=True, text=True)
    if error is None:
        assert result.returncode == 0, result.stderr
    else:
        assert result.returncode == 2, (args, result.returncode, result.stderr)
        assert error in result.stderr and 'Traceback' not in result.stderr, result.stderr
    return result.stdout


def tiff_hashes(folder):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.glob('*.tif'))}


def verify(work):
    # An actual unmodified earlier export is essential to test the migration path.
    shutil.copytree(PROJECT/'examples/control', work/'control')
    original = (PROJECT/'examples/control.json').read_bytes()
    legacy = work/'legacy.json'
    legacy.write_bytes(original)
    source_hashes = tiff_hashes(work/'control')
    baseline = work/'baseline'
    assert 'unverified' in run('list', legacy)
    run('export', legacy, baseline)
    accepted = tiff_hashes(baseline)
    assert accepted and legacy.read_bytes() == original
    portable = baseline/'recipe.json'
    current = json.loads(portable.read_bytes())
    assert current['lock']['record_sha256']
    assert run('list', portable).splitlines()[0] == 'LOCKED'
    run('export', portable, work/'again')
    assert tiff_hashes(work/'again') == accepted

    rejected = []
    def reject(name, path, value, message):
        path.write_text(json.dumps(value))
        out = work/('rejected-'+name)
        run('export', path, out, error=message)
        assert not out.exists() and not list(work.glob('.'+out.name+'-*'))
        rejected.append(name)

    old = json.loads(original)
    bad = work/'damaged-old.json'
    changed = copy.deepcopy(old)
    changed['lock']['base'][0] *= .85
    reject('legacy-base', bad, changed, 'Legacy lock.base')
    changed = copy.deepcopy(old)
    del changed['lock']['measurements']
    reject('missing-measurements', bad, changed, 'missing measurements')
    changed = copy.deepcopy(old)
    changed['lock']['measurements']['neutral']['valid'] -= 1
    reject('legacy-sample-count', bad, changed, 'Legacy lock.measurements')

    bad = baseline/'damaged.json'
    changed = copy.deepcopy(current)
    changed['lock']['gain'][0] *= .94
    reject('current-gain', bad, changed, 'checksum mismatch')
    run('list', bad, error='checksum mismatch')
    del changed['lock']['record_sha256']
    reject('removed-checksum-and-wrong-gain', bad, changed, 'Legacy lock.gain')
    run('lock', bad)
    run('export', bad, work/'remeasured')
    assert tiff_hashes(work/'remeasured') == accepted
    reject('wrong-root-type', bad, [], 'expected a JSON object')
    changed = copy.deepcopy(current)
    del changed['frames'][1]['gain']
    reject('missing-frame-gain', bad, changed, 'frames[1]: missing gain')
    changed = copy.deepcopy(current)
    changed['frames'][1]['bypass'] = 'false'
    reject('mistyped-bypass', bad, changed, 'boolean bypass')

    source = work/'control'/Path(old['frames'][0]['path']).name
    withheld = work/'withheld.tif'
    source.rename(withheld)
    try:
        run('export', legacy, work/'unverified', error='Restore the reference TIFF')
        assert not (work/'unverified').exists()
    finally:
        withheld.rename(source)
    assert tiff_hashes(work/'control') == source_hashes
    return {'rejected_recipes': rejected, 'legacy_copy_unchanged': True,
            'source_tiff_hashes_unchanged': True, 'missing_legacy_reference_rejected': True,
            'legacy_current_reopened_and_repaired_tiff_hashes': accepted}


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(verify(Path(tmp)), indent=2))
