"""Fault and retry probes for the four-file output bundle."""
from hashlib import sha256
from pathlib import Path
import shutil
import os
import tempfile
from unittest.mock import patch
import subprocess
import sys
import plate


def hashes(folder):
    return {p.name: sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.iterdir()) if p.is_file()}


def cli(layout, out):
    return subprocess.run([sys.executable, '-B', 'plate.py', layout, '--out', str(out)],
                          capture_output=True, text=True)


def main():
    src = 'examples/cluster.json'
    failure = False
    with tempfile.TemporaryDirectory() as root:
        reference = Path(root)/'reference'
        assert cli(src, reference).returncode == 0
        for name in sorted(hashes(Path('demo'))):
            dest = Path(root)/name
            shutil.copytree('demo',dest)
            obstacle = dest/name
            obstacle.unlink()
            obstacle.mkdir()
            before = hashes(dest)
            result = cli(src, dest)
            changed = [k for k,h in before.items() if hashes(dest).get(k) != h]
            print(f'obstacle={name} rc={result.returncode} changed={changed}')
            failure |= result.returncode!=2 or bool(changed) or not obstacle.is_dir()
            obstacle.rmdir()
            assert cli(src,dest).returncode==0 and hashes(dest)==hashes(reference)
        assert not failure, 'failed export changed previous artifacts'
        locked = Path(root)/'locked'
        shutil.copytree('demo',locked)
        before = hashes(locked)
        (locked/'.switchplate-publish').mkdir()
        result = cli(src,locked)
        assert result.returncode == 2 and hashes(locked) == before
        assert (locked/'.switchplate-publish').is_dir()
        print('concurrent writer lock: refused second commit; original suite unchanged')
        for missing in (False, True):
            dest = Path(root)/f'injected-{missing}'
            shutil.copytree('demo',dest)
            if missing:
                (dest/'coordinates.csv').unlink()
            before = hashes(dest)
            replace = os.replace
            calls = 0
            def fail_third(source,target):
                nonlocal calls
                calls += 1
                if calls == 3:
                    raise OSError('simulated commit-time I/O failure')
                return replace(source,target)
            try:
                with patch.object(os,'replace',fail_third):
                    plate.export(Path(src),dest,19.05,14,14)
            except OSError as err:
                assert str(err)=='simulated commit-time I/O failure'
            else:
                raise AssertionError('injection missed commit')
            assert hashes(dest)==before and set(p.name for p in dest.iterdir())==set(before)
            assert cli(src,dest).returncode==0 and hashes(dest)==hashes(reference)
            print(f'failed third replace with missing file={missing}: original set restored; retry matches reference')
if __name__=='__main__':
    main()
