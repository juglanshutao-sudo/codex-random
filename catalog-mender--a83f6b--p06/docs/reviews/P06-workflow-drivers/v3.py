"""Independent final-workflow acceptance cases through the public CLI."""
from pathlib import Path
import json, subprocess, sys, os, tempfile, gettext
from replay import settings, workspace, compiler

args = settings()
project = args.project_root
temporary = workspace()
p = project / 'catalog_mender.py'
tmp = Path(temporary.name)
gnu = compiler()

def cmd(*args, status=0):
    r = subprocess.run([str(x) for x in args], capture_output=True, text=True)
    assert r.returncode == status, (args, r.stderr, r.stdout)
    return r.stdout

def cli(*a, status=0):
    return cmd(sys.executable, '-B', p, *a, status=status)

def compile(po):
    if not gnu:
        return None
    target = tmp / 'build.mo'
    cmd(gnu, '-o', target, po)
    with target.open('rb') as f:
        return gettext.GNUTranslations(f)

def file(name, s):
    a = tmp / name
    a.write_text(s)
    return a
h = 'msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n"Language: fr\\n"\n"Plural-Forms: nplurals=2; plural=n>1;\\n"\n\n'

def entry(ctx='rack', a='Bobine', b='Bobines'):
    return '# note atelier\n' + f'msgctxt "{ctx}"\nmsgid "Roll"\nmsgid_plural "Rolls"\nmsgstr[0] "{a}"\nmsgstr[1] "{b}"\n'
old = file('fr.po', h + entry() + entry('tape', 'Rouleau', 'Rouleaux'))
gone = file('gone.pot', h)
back = file('back.pot', h + entry(a='', b=''))
archive = tmp / 'archive.po'
cli('refresh', gone, old, '-o', archive)
compile(archive)
j = json.loads(cli('history', archive, '--context', 'rack', '--msgid', 'Roll', '--json'))['archives']
assert len(j) == 1 and j[0]['translations'] == {'0': 'Bobine', '1': 'Bobines'}
fresh = tmp / 'fresh.po'
cli('refresh', back, archive, '-o', fresh)
if gnu:
    assert compile(fresh).npgettext('rack', 'Roll', 'Rolls', 2) == 'Rolls'
sug = tmp / 'sug.po'
s = cli('refresh', back, archive, '--suggest-archived', '-o', sug)
assert '1 offered' in s and 'fuzzy' in json.loads(cli('audit', sug, '--json', status=1))['items'][0]['issues']
if gnu:
    assert compile(sug).npgettext('rack', 'Roll', 'Rolls', 2) == 'Rolls'
flat = sug.read_text().replace('#, fuzzy\n', '', 1)
confirm = file('confirm.po', flat)
if gnu:
    assert compile(confirm).npgettext('rack', 'Roll', 'Rolls', 2) == 'Bobines'
second = tmp / 'archive2.po'
cli('refresh', gone, confirm, '-o', second)
compile(second)
amb = tmp / 'amb.po'
s = cli('refresh', back, second, '--suggest-archived', '-o', amb)
assert '0 offered' in s and '1 ambiguous' in s, (s,)
if gnu:
    assert compile(amb).npgettext('rack', 'Roll', 'Rolls', 2) == 'Rolls'
prior = json.loads(cli('history', amb, '--context', 'rack', '--json'))['archives']
assert len(prior) == 2 and all((r['translations']['1'] == 'Bobines' for r in prior))
print('Scoped archive, unique fuzzy offer and duplicate-history ambiguity verified.')
if gnu:
    print('GNU runtime excluded the fuzzy candidate and returned Bobines after confirmation.')
