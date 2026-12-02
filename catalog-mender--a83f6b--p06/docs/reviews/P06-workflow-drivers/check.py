"""Independent regression cases through the public CLI."""
from pathlib import Path
import gettext, os, subprocess, sys, tempfile, json
from replay import settings, workspace, compiler

args = settings()
project = args.project_root
temporary = workspace()
d = Path(temporary.name)
product = project
app = product / 'catalog_mender.py'
gnu = compiler()

def cmd(args):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    print(Path(args[0]).name, 'return', r.returncode, r.stderr.strip().replace(str(d), '$TMP') or (r.stdout.strip() if len(r.stdout) < 260 else 'JSON output'))
    return r

def cli(*argv):
    return cmd([sys.executable, '-B', app, *argv])

def compile(po):
    if not gnu:
        return None
    mo = d / 'compiled.mo'
    r = cmd([gnu, '-o', mo, po])
    assert r.returncode == 0, r.stderr
    with mo.open('rb') as h:
        return gettext.GNUTranslations(h)
head = 'msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n"Language: es\\n"\n"Plural-Forms: nplurals=2; plural=n != 1;\\n"\n\n'
po = d / 'es.po'
pot = d / 'ui.pot'
out = d / 'next.po'
old = 'msgctxt "counter"\nmsgid "Spool"\nmsgid_plural "Spools"\nmsgstr[0] "Bobina"\nmsgstr[1] "Bobinas"\n'
po.write_text(head + old)
pot.write_text(head + '#: ui.py:7\n' + old.replace('Bobina', '').replace('msgstr[1] "s"', 'msgstr[1] ""'))
print('normal start')
assert cli('refresh', pot, po, '-o', out).returncode == 0
trans = compile(out)
if gnu:
    assert trans.npgettext('counter', 'Spool', 'Spools', 2) == 'Bobinas'
assert cli('audit', out, '--json').returncode == 0
again = d / 'again.po'
assert cli('refresh', pot, out, '-o', again).returncode == 0 and again.read_bytes() == out.read_bytes()
if gnu:
    print('plural runtime', trans.npgettext('counter', 'Spool', 'Spools', 2), 'byte-stable reopen')
print('changed plural source')
pot.write_text(pot.read_text().replace('"Spools"', '"Replacement spools"'))
assert cli('refresh', pot, po, '-o', out).returncode == 0
compile(out)
print('fuzzy + previous source + new reference')
po.write_text(head + '#, fuzzy\n#| msgid "Ancestor"\nmsgid "Spool"\nmsgstr "Bobina"\n')
pot.write_text(head + '#: controls.py:91\nmsgid "Spool"\nmsgstr ""\n')
assert cli('refresh', pot, po, '-o', out).returncode == 0
compile(out)
print('shipped example')
example = d / 'example.po'
assert cli('refresh', product / 'examples/messages.pot', product / 'examples/pl.po', '-o', example).returncode == 0
compile(example)
print('malformed input')
prev = out.read_bytes()
po.write_text(head + 'msgid "A"\nmsgstr "unfinished\n')
r = cli('refresh', pot, po, '-o', out)
assert r.returncode == 2 and out.read_bytes() == prev
