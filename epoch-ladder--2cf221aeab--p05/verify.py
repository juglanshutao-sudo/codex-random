"""Differential and CLI verification. All fixtures and APT state live in a temporary directory."""
import gzip
import json
import os
import pwd
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from epoch_ladder import compare

ROOT = Path(__file__).resolve().parent


def run(*args, code=0):
    p = subprocess.run(args, text=True, capture_output=True, env=dict(os.environ, LC_ALL='C'))
    if p.returncode != code:
        raise AssertionError((args, p.returncode, p.stdout, p.stderr))
    return p.stdout


def cli(*args, code=0):
    return run(sys.executable, '-B', str(ROOT/'epoch_ladder.py'), *args, code=code)


def oracle_versions():
    rng = random.Random(6137)
    pool = ['1', '1-0', '0:1', '1.0000001', '1.1', '1~~', '1~beta', '1+ds', '1a', '1-0.0']
    for i in range(80):
        upstream = f"{rng.randrange(4)}.{rng.randrange(12):02}" + rng.choice(['', '~rc1', '.1', '+git9', 'a'])
        pool.append(rng.choice(['', '1:', '0:']) + upstream + rng.choice(['', '-1', '-0~exp', '-1+b1']))
    pairs = [(a,b) for a in pool[:10] for b in pool[:10]] + [tuple(rng.choices(pool,k=2)) for _ in range(250)]
    for a,b in pairs:
        run('dpkg', '--compare-versions', a, {-1:'lt',0:'eq',1:'gt'}[compare(a,b)], b)
    return len(pairs)


def oracle_policy(d):
    for sub in ('lists/partial', 'archives/partial', 'repo', 'empty'):
        (d/sub).mkdir(parents=True)
    packages = d/'repo/Packages'
    status = d/'status'
    sources = d/'sources.list'
    pref = d/'preferences'
    sources.write_text(f'deb [trusted=yes] file:{d}/repo ./\n')
    template = 'Package: fixture-box\nVersion: {}\nArchitecture: amd64\nMaintainer: Fixture <fixture@example.invalid>\nDescription: fixture\n'
    packages.write_text(template.format('1.0~rc1') + 'Filename: pool/mock.deb\nSize: 1\n')
    status.write_text(template.format('1.0') + 'Status: install ok installed\n')
    cfg = {
        'Dir::Etc::sourcelist': sources, 'Dir::Etc::sourceparts': d/'empty',
        'Dir::Etc::preferences': pref, 'Dir::Etc::preferencesparts': d/'empty',
        'Dir::State::lists': d/'lists', 'Dir::State::status': status,
        'Dir::Cache::archives': d/'archives', 'Dir::Cache::pkgcache': '',
        'Dir::Cache::srcpkgcache': '', 'APT::Architecture': 'amd64',
        'APT::Sandbox::User': pwd.getpwuid(os.getuid()).pw_name,
        'Acquire::Languages': 'none', 'Dir::Log': d,
    }
    opts = [s for k,v in cfg.items() for s in ('-o', f'{k}={v}')]
    # Disable host hooks, which could otherwise run after a successful update.
    aptconf = d/'apt.conf'
    aptconf.write_text(f'Dir::Etc::Parts "{d}/empty";\nDir::Etc::Main "/dev/null";\n')
    old = os.environ.get('APT_CONFIG')
    os.environ['APT_CONFIG'] = str(aptconf)
    try:
        run('/usr/bin/apt-get', *opts, 'update')
        out = []
        for weight in (1, 99, 100, 500, 999, 1000, 1001, -1):
            pref.write_text(f'Package: fixture-box\nPin: version 1.0~rc1\nPin-Priority: {weight}\n')
            report = run('apt-cache', *opts, 'policy', 'fixture-box')
            match = re.search(r'^  Candidate: (.+)$', report, re.M)
            actual = json.loads(cli('--status', status, '--source', 'archive', str(weight), packages, '--json'))
            predicted = actual['packages'][0]['candidate']
            assert match and match[1] == predicted, (weight, report, actual)
            out.append([weight, predicted])
        return out
    finally:
        if old is None:
            del os.environ['APT_CONFIG']
        else:
            os.environ['APT_CONFIG'] = old


def oracle_status(d):
    path = d/'status'
    template = ('Package: scope-test\nArchitecture: amd64\nVersion: 7\n'
                'Maintainer: Reviewer <review@example.invalid>\nDescription: probe\nStatus: {}\n')
    cases = []
    for first in ('install', 'unknown', 'hold', 'deinstall', 'purge'):
        cases.append((f'{first} ok installed', True, True))
    cases.extend([('INSTALL REINSTREQ INSTALLED', True, True), ('unknown ok config-files', True, False),
                  ('hold reinstreq unpacked', True, False), ('bogus nonsense installed', False, False),
                  ('install nonsense installed', False, False), ('purge ok unknown-state', False, False),
                  ('bogus ok config-files', False, False), ('hold broken unpacked', False, False),
                  ('hold installed', False, False)])
    for words, valid, retained in cases:
        path.write_text(template.format(words))
        expected = 0 if valid else 2
        run('dpkg-query', f'--admindir={d}', '-W', 'scope-test', code=expected)
        result = subprocess.run([sys.executable, '-B', ROOT/'epoch_ladder.py', '--status', path, '--json'],
                                capture_output=True, text=True)
        assert result.returncode == expected, (words, result)
        if valid:
            assert json.loads(result.stdout)['counts']['retain'] == int(retained), words
        else:
            assert f'{path}:1:' in result.stderr and 'Status' in result.stderr, result.stderr
    return len(cases)


def verify_sweep(d):
    args = ['--status', ROOT/'examples/status', '--source', 'testing', '500', ROOT/'examples/testing']
    def audit(weight, *extra):
        return json.loads(cli(*args, '--source', 'stable', str(weight), ROOT/'examples/stable', '--json', *extra))

    report = audit(1000, '--sweep', 'stable')
    assert report == json.loads((ROOT/'evidence/sweep.json').read_text())
    assert report['sweep_source'] == 'stable'
    sampled = {-32768, -1, 0, 1, 99, 100, 101, 499, 500, 501, 998, 999, 1000, 1001, 32767}
    checked = 0
    for weight in sorted(sampled):
        for row, actual in zip(report['packages'], audit(weight)['packages']):
            band, = [b for b in row['priority_ranges'] if b['min'] <= weight <= b['max']]
            win = next((r for r in actual['offers'] if r['reason'] == 'selected'), {})
            expected = dict(candidate=actual['candidate'], action=actual['action'],
                            source=win.get('source'), line=win.get('line'))
            assert band['outcome'] == expected, (weight, band, expected)
            checked += 1
    for row in report['packages']:
        bounds = row['priority_ranges']
        assert bounds[0]['min'] == -32768 and bounds[-1]['max'] == 32767
        for left, right in zip(bounds, bounds[1:]):
            assert left['max'] + 1 == right['min'] and left['outcome'] != right['outcome']
    cli(*args, '--sweep', 'absent', code=2)
    return checked


def flows(d):
    args = ['--status', ROOT/'examples/status']
    a = ['--source', 'stable', '1000', ROOT/'examples/stable']
    b = ['--source', 'testing', '500', ROOT/'examples/testing']
    expected = (ROOT/'evidence/sample.json').read_text()
    assert cli(*args, *a, *b, '--json') == cli(*args, *b, *a, '--json') == expected
    cli(*args, *a, *b, '--fail-downgrade', code=1)
    archive = d/'index with space.gz'
    archive.write_bytes(gzip.compress((ROOT/'examples/stable').read_bytes()))
    assert cli(*args, *a[:3], archive, *b, '--json') == expected
    for bad in ['Version: 1\n', ' Foo\n', 'Package: ok\nPackage: ok\n', 'Package: ok\nArchitecture: all\nVersion: orphan']:
        broken = d/'broken'
        broken.write_text(bad)
        cli(*args, '--source','bad','500',broken,code=2)
    cli(*args, *a, *a, code=2)
    excluded = json.loads(cli(*args, '--source','bad','-1',ROOT/'examples/stable','--json'))
    assert excluded['counts']['unavailable'] == 1
    live = '/var/lib/dpkg/status'
    report = json.loads(cli('--status',live,'--json'))
    assert report['counts']['retain'] == len(report['packages'])
    return len(report['packages'])


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as temp:
        d = Path(temp)
        print(json.dumps({'dpkg':run('dpkg','--version').splitlines()[0], 'apt':run('apt-cache','--version').strip(),
                          'version_pairs':oracle_versions(), 'apt_candidates':oracle_policy(d),
                          'status_oracle_cases':oracle_status(d), 'sweep_selections':verify_sweep(d),
                          'installed_snapshot_retain':flows(d)},indent=2))
