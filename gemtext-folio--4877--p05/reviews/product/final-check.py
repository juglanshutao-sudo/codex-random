"""Run with python3 from anywhere beneath the project."""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit, unquote
from tempfile import TemporaryDirectory
from subprocess import run
from hashlib import sha256
import sys, json
root = Path(__file__).resolve().parents[2]
def cli(*args, code=0):
    p=run([sys.executable,'-B',root/'folio.py',*args],capture_output=True,text=True)
    assert p.returncode==code,(p.stdout,p.stderr)
    return p
with TemporaryDirectory() as temp:
    d=Path(temp); book=d/'sample.epub'; m=root/'example/folio.json'
    cli('build',m,book); cli('check',m); h=sha256(book.read_bytes()).hexdigest()
    assert h==sha256((root/'example/fog-radio.epub').read_bytes()).hexdigest()
    manifest=json.loads(m.read_bytes()); rows=json.loads(cli('links',m).stdout)
    with ZipFile(book) as z:
        expected=[]; nav_targets=0
        for i,source in enumerate(manifest['chapters'],1):
            doc=ET.fromstring(z.read(f'EPUB/chapter-{i:03d}.xhtml'))
            for a in doc.findall('.//{*}a'): expected.append((source,a.text,a.attrib['href']))
        assert expected==[(r['source'],r['label'],r['resolved']) for r in rows]
        for r in rows:
            line=(m.parent/manifest['root']/r['source']).read_text().splitlines()[r['line']-1]
            assert line.lstrip().startswith('=>') and r['original'] in line and r['label'] in line
            u=urlsplit(r['resolved']); assert r['external']==bool(u.scheme)
            if not u.scheme:
                target=ET.fromstring(z.read('EPUB/'+u.path))
                assert not u.fragment or unquote(u.fragment) in [n.get('id') for n in target.iter()]
    print('EPUB digest',h,'source-line ↔ XHTML rows',len(rows),'external',sum(r['external'] for r in rows))
    src=d/'index.gmi'; man=d/'cfg.json'; meta=dict(manifest,root='.',chapters=['index.gmi'])
    man.write_text(json.dumps(meta)); src.write_text('# Straße\n=> #straße Natural\n=> #strasse Folded\n')
    actual=json.loads(cli('links',man).stdout)
    assert [r['resolved'] for r in actual]==['chapter-001.xhtml#strasse']*2
    print('Both Unicode fragment spellings resolve to',actual[0]['resolved'])
    src.write_text('# Test\n=> https://example.org:abc/page Bad\n')
    assert 'index.gmi:2' in cli('build',man,book,code=1).stderr
    src.write_text('# Test\n'); man.write_text(man.read_text().replace('"chapters":', '"chapters":["missing.gmi"],"chapters":'))
    for mode in ('check','build'):
        args=(book,) if mode=='build' else ()
        assert 'duplicate manifest field' in cli(mode,man,*args,code=1).stderr
    assert sha256(book.read_bytes()).hexdigest()==h
    print('Invalid port and duplicate field refused. Existing publication digest preserved.')
