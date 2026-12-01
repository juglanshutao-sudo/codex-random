"""Run from the archived P05 project directory."""
import json, subprocess, tempfile, sys, shlex, gettext, io
from pathlib import Path
sys.path.insert(0,str(Path('vendor').resolve()))
import polib

def run(*args):
    a=[sys.executable,'-B','bridge.py',*map(str,args)]
    p=subprocess.run(a,capture_output=True,text=True)
    print('$',shlex.join(a),'\n',p.returncode,p.stdout,p.stderr,sep=' ')
    return p.returncode

def counts(po):
    cat = polib.pofile(str(po))
    mo = gettext.GNUTranslations(io.BytesIO(cat.to_binary()))
    return [mo.npgettext('widgets','item','items',n) for n in (0,1,3,88001,10**8)]
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    src=root/'original.po'
    src.write_text('msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n"Plural-Forms: nplurals=2; plural=n!=1;\\n"\n\n#. keep\n#, c-format\nmsgctxt "widgets"\nmsgid "item"\nmsgid_plural "items"\nmsgstr[0] "un"\nmsgstr[1] "plusieurs"\n\nmsgid "open"\nmsgstr "ouvrir"\n',encoding='utf8')
    for name,rule in [('reversed','n==1'),('distant','n==1 || n==88001 ? 1 : 0'),('unsupported','n*n!=1')]:
        out=root/name
        rc=run(src,'--rule','nplurals=2; plural='+rule+';','--out',out)
        if name=='unsupported':
            assert rc==2 and not out.exists()
            continue
        assert rc==0
        report=json.loads((out/'review.json').read_text())
        print(json.dumps(report['proof']),report['entries'][0]['slots'])
        if name=='reversed':
            dest=out/'candidate.po'
            assert counts(src)==counts(dest)==['plusieurs','un','plusieurs','plusieurs','plusieurs']
            assert polib.pofile(str(dest)).find('open').msgstr=='ouvrir'
            assert polib.pofile(str(dest)).find('item').flags==['c-format']
            print('compiled GNUTranslations',counts(dest))
        else:
            decision=report['entries'][0]['slots'][1]
            assert decision['status']=='conflict' and [c['least_n'] for c in decision['candidates']]==[1,88001]
            assert 'fuzzy' in polib.pofile(str(out/'candidate.po')).find('item').flags
    src.write_text(src.read_text().replace('#, c-format\n','# ,unused\n#, c-format, fuzzy\n\n'))
    print('independent reader sees flags',polib.pofile(str(src)).find('item').flags)
    out=root/'blank-flag'
    assert run(src,'--rule','nplurals=2; plural=n==1;','--out',out)==0
    entry=json.loads((out/'review.json').read_text())['entries'][0]
    print('worksheet',entry['candidate_fuzzy'],[s['status'] for s in entry['slots']])
    dest=out/'candidate.po'
    print('reopened flags',polib.pofile(str(dest)).find('item').flags,'compiled',counts(dest))
    assert entry['candidate_fuzzy'] and all(s['status']=='source_fuzzy' for s in entry['slots']), 'lost original fuzzy state'
