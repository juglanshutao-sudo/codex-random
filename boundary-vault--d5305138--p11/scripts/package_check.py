"""Build from a source archive, install the wheel, test outside the source cwd."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

from common import ROOT, fixture, sha, work_parent, write_json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='evidence/v3/package-check.json')
    args = parser.parse_args()
    transcript = []
    with tempfile.TemporaryDirectory(dir=work_parent()) as temp:
        work = Path(temp)
        (work / 'tmp').mkdir()
        env = dict(os.environ, TMPDIR=str(work / 'tmp'), PIP_NO_CACHE_DIR='1', PYTHONNOUSERSITE='1')
        env.pop('PYTHONPATH', None)

        def command(argv, cwd=ROOT, expected=0, fault=None):
            process_env = dict(env)
            process_env.pop('BOUNDARY_VAULT_FAULT', None)
            if fault:
                process_env['BOUNDARY_VAULT_FAULT'] = fault
            p = subprocess.run(list(map(str, argv)), cwd=cwd, env=process_env, capture_output=True, text=True)
            transcript.append({'command': [str(a).replace(str(work), '<work>') for a in argv],
                               'cwd': str(cwd).replace(str(work), '<work>'), 'exit': p.returncode, 'fault': fault,
                               'stdout': p.stdout.replace(str(work), '<work>'),
                               'stderr': p.stderr.replace(str(work), '<work>')})
            if p.returncode != expected:
                raise RuntimeError(p.stdout + p.stderr)
            return p.stdout

        command([sys.executable, 'setup.py', 'sdist', '--dist-dir', work / 'sdist'])
        source_package = next((work / 'sdist').glob('*.tar.gz'))
        command([sys.executable, '-m', 'pip', 'wheel', '--no-deps', '--no-build-isolation',
                 '--no-cache-dir', '--wheel-dir', work / 'wheels', source_package])
        wheel = next((work / 'wheels').glob('*.whl'))
        environment = work / 'venv'
        command([sys.executable, '-m', 'venv', environment])
        python = environment / 'bin/python'
        executable = environment / 'bin/boundary-vault'
        command([python, '-m', 'pip', 'install', '--no-index', '--no-deps', wheel], cwd=work)
        imported = command([python, '-c', 'import boundary_vault; print(boundary_vault.__file__)'], cwd=work).strip()
        assert str(environment) in imported, imported
        source = work / 'source'
        source.mkdir()
        payload = fixture('installed-wheel', 210123)
        (source / 'payload.bin').write_bytes(payload)
        repo, target = work / 'repo', work / 'target'
        version = command([executable, '--version'], cwd=work).strip()
        assert version == '1.1.0', version
        command([executable, 'init', repo], cwd=work)
        snap = json.loads(command([executable, 'snapshot', repo, source], cwd=work))
        check = json.loads(command([executable, 'verify', repo, '--all'], cwd=work))
        command([executable, 'restore', repo, snap['snapshot'], '--into', target], cwd=work)
        restored = (target / 'payload.bin').read_bytes()
        assert restored == payload and check['ok']
        (source / 'payload.bin').write_bytes(fixture('installed-wheel-interrupted', 250137))
        command([executable, 'snapshot', repo, source], cwd=work, expected=86, fault='tree_published')

        def namespace_hashes():
            return {str(path.relative_to(repo)): sha(path.read_bytes())
                    for path in repo.rglob('*') if path.is_file()}

        before = namespace_hashes()
        plan = json.loads(command([executable, 'recover', repo], cwd=work))
        assert before == namespace_hashes() and plan['candidate_count'] > 0
        applied = json.loads(command([executable, 'recover', repo, '--apply',
                                      '--expect-plan', plan['plan_token']], cwd=work))
        assert applied['completed'] and applied['removed_entries'] == plan['candidate_count']
        repeat = json.loads(command([executable, 'recover', repo, '--apply'], cwd=work))
        assert repeat['removed_entries'] == 0
        after = json.loads(command([executable, 'verify', repo, '--all'], cwd=work))
        command([executable, 'restore', repo, snap['snapshot'], '--into', work / 'after-recovery'], cwd=work)
        restored_after = (work / 'after-recovery/payload.bin').read_bytes()
        assert restored_after == payload and after['ok']
        release_dir = ROOT / 'releases'
        release_dir.mkdir(exist_ok=True)
        artifacts = []
        for artifact in (source_package, wheel):
            destination = release_dir / artifact.name
            shutil.copy2(artifact, destination)
            artifacts.append({'path': str(destination.relative_to(ROOT)),
                              'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())})
        report = {'ok': True, 'version': version,
                  'method': 'sdist -> wheel -> clean venv -> CLI from non-source cwd',
                  'python': platform.python_version(), 'platform': platform.platform(),
                  'installed_import': imported.replace(str(work), '<work>'),
                  'input_sha256': sha(payload), 'restored_sha256': sha(restored),
                  'verified': check, 'recovery': {'dry_run_unchanged': True, 'plan': plan, 'apply': applied,
                    'repeat_removed_entries': repeat['removed_entries'], 'verified_after': after,
                    'restored_after_sha256': sha(restored_after)},
                  'artifacts': artifacts, 'commands': transcript}
    write_json(args.out, report)
    print(f'Saved {args.out}: source archive built into wheel; installed CLI verified and restored {len(payload)} bytes.')


if __name__ == '__main__':
    main()
