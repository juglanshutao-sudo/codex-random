"""Check real CLI output against hand-labelled cases in a temporary directory."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent
FONTS = [ROOT/'examples/fonts'/name for name in ('Dispatch.ttf','Archive.ttf','NaskhDesk.ttf','Signals.ttf')]

def cli(*args, code=0):
    proc = subprocess.run([sys.executable, str(ROOT/'glyph_relay.py'), *map(str,args)], capture_output=True)
    assert proc.returncode == code, (args,code,proc.stdout,proc.stderr)
    assert b'Traceback' not in proc.stderr
    return proc.stdout.decode()

def chain(paths):
    return [val for p in paths for val in ('--font',p)]

def test(folder):
    source, result = folder/'source.txt', folder/'result.json'
    def audit(text, fonts=FONTS, fail=False):
        source.write_bytes(text.encode('utf8'))
        cli('audit','--text',source,*chain(fonts),'--out',result,*(['--fail-on-missing'] if fail else []),code=3 if fail else 0)
        report = json.loads(result.read_bytes())
        raw = source.read_bytes()
        rows = report['clusters']
        assert ''.join(r['text'] for r in rows) == text
        for row in rows:
            a,b = row['scalars']
            c,d = row['utf8']
            assert text[a:b] == raw[c:d].decode() == row['text']
        return report

    original = (ROOT/'examples/invitation.txt').read_bytes().decode()
    r = audit(original,fail=True)
    assert r['summary'] == dict(clusters=64,runs=22,candidate=58,missing=3,layout=3)
    by_text = {x['text']:x for x in r['clusters']}
    accent = by_text['e\u0301']
    assert accent['font']=='F2' and accent['candidates'][0]['gaps'] == [{'code':'U+0301','reason':'no-glyph'}]
    assert by_text['👩‍🔬']['font']=='F4' and by_text['👩‍🔬']['layout_inputs']==['U+200D']
    assert by_text['♥️']['candidates'][-1]['covered'][0]['via']=='cmap14-default'
    assert all(by_text[k]['status']=='missing' for k in '東京→')
    assert all(by_text[k]['font']=='F3' for k in 'القاعةب')
    assert 'cmap14-default' in cli('inspect',result,'--cluster',56)
    cli('inspect',result,'--cluster','-1',code=2)
    cli('replay',result,'--text',source,*chain(FONTS))
    r['runs'][0]['font']='F4'
    result.write_text(json.dumps(r),encoding='utf8')
    cli('replay',result,'--text',source,*chain(FONTS),code=2)
    print('PASS multilingual invitation, per-font reasons, full evidence reopen, tampered replay')

    r = audit('A\r\nA\t\u2066B\u2069')
    assert [x['text'] for x in r['clusters']]==['A','\r\n','A','\t','\u2066','B','\u2069']
    assert [x['status'] for x in r['clusters']].count('layout')==4
    r = audit('🇯🇵👍🏽👩\u200d🔬A\ufe0f\n\ufe0f')
    assert [(x['text'], x['status']) for x in r['clusters']]==[
        ('🇯🇵','cmap-candidate'),('👍🏽','cmap-candidate'),('👩\u200d🔬','cmap-candidate'),
        ('A\ufe0f','missing'),('\n','layout'),('\ufe0f','missing')]
    assert r['clusters'][-1]['candidates'][0]['gaps'][0]['reason']=='unpaired-selector'
    assert r['clusters'][3]['candidates'][0]['gaps'][0]['reason']=='variation-unmapped'
    assert audit('')['runs']==[] and audit('')['clusters']==[]
    assert audit('a',FONTS[1::-1])['clusters'][0]['font']=='F1'
    print('PASS byte/scalar spans, CRLF, bidi, flag, skin modifier, ZWJ, unsupported and lone selectors, empty input')

    with TTFont(FONTS[-1]) as face:
        table = next(t for t in face['cmap'].tables if t.format==14)
        table.uvsDict[0xe0100] = [(ord('A'),face.getBestCmap()[0x2665])]
        alt = folder/'variation.ttf'
        face.save(alt)
    r = audit('A\U000e0100', [FONTS[0],alt])
    assert r['clusters'][0]['font']=='F2'
    assert r['clusters'][0]['candidates'][1]['covered'][0]['via']=='cmap14-nondefault'
    assert 'cmap14-nondefault' in cli('inspect',result,'--cluster',0)
    # A mark-only face and a base-only face must not split one cluster between them.
    with TTFont(FONTS[1]) as face:
        for t in face['cmap'].tables:
            t.cmap.pop(ord('e'),None)
        mark = folder/'mark.ttf'
        face.save(mark)
    assert audit('e\u0301',[FONTS[0],mark])['clusters'][0]['status']=='missing'
    print('PASS supplementary selector with nondefault glyph and no nominal base, disjoint font coverage')

    old = result.read_bytes()
    source.write_bytes(b'\xff')
    cli('audit','--text',source,*chain(FONTS),'--out',result,code=2)
    assert result.read_bytes()==old
    source.write_text('valid',encoding='utf8')
    bad = folder/'bad.ttf'
    for content in (b'ttcf', b'OTTO\0\0\0\0'):
        bad.write_bytes(content)
        cli('audit','--text',source,'--font',bad,'--out',result,code=2)
        assert result.read_bytes()==old
    cli('audit','--text',source,*chain(FONTS),'--out',source,code=2)
    assert source.read_text()=='valid'
    result.write_text('{"x":1}')
    cli('inspect',result,code=2)
    print('PASS invalid UTF-8 and font, overlap, invalid report, previous export retained')

if __name__=='__main__':
    with TemporaryDirectory(prefix='glyph-relay-') as tmp:
        test(Path(tmp))
