from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parents[1] / 'products'
PROJECTS = {11:'branch-buffer',12:'metric-lexicon',15:'umbra-score',16:'palette-apprentice'}
P = int(sys.argv[1])
PRODUCT = BASE / f'{PROJECTS[P]}--7ef6--p{P}'
ENV = {**os.environ, 'PYTHONDONTWRITEBYTECODE':'1'}

def run(*args, rc=0, stdin=None):
    arglist = [str(a) for a in args]
    if arglist[0].endswith('.py'):
        arglist[:0] = [sys.executable, '-B']
    if arglist[0].endswith('.mjs'):
        arglist[:0] = ['node']
    p = subprocess.run(arglist, input=stdin, cwd=PRODUCT, env=ENV,
                       capture_output=True, text=not isinstance(stdin, bytes))
    assert p.returncode == rc, (p.args, p.returncode, p.stdout, p.stderr)
    return p

def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), 'utf-8')
    return path

def rows(p):
    return [json.loads(x) for x in p.stdout.splitlines()]

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def branch(t):
    archive, dog, cat = [t/x for x in ('archive.json','dog.txt','cat.txt')]
    r = rows(run('branch.py','demo.json','--save',archive,'--export',dog))
    assert dog.read_bytes() == '犬😀\n'.encode()
    assert [x['parent'] for x in r[6]['result']] == [None,0,0]
    assert r[4]['result'] == [1,0] and r[5]['result'] == 3
    r = rows(run('branch.py',archive,'--append','reopen.json','--export',cat))
    assert r[0]['step'] == 8 and r[0]['head'] == 1 and cat.read_bytes() == '猫😀!\n'.encode()
    print('demo byte exports, two parent links, and fresh-process checkout verified')
    initial = '\u0301a\r\n\r😀\x85\n'
    trace = t/'independent.json'
    versions = [initial]
    commands, expected = [], []
    def query(op, value, **fields):
        commands.append(dict(op=op, **fields))
        expected.append(value)
    def all_coords(s):
        for i in range(len(s)+1):
            pre = s[:i]
            line, column = pre.count('\n'), len(pre.rsplit('\n',1)[-1])
            query('position',[line,column],at=i)
            query('offset',i,line=line,column=column)
    all_coords(initial)
    query('edit',1,start=0,end=len(initial),text='')
    all_coords('')
    query('edit',2,start=0,end=0,text='x\n\n')
    all_coords('x\n\n')
    query('checkout',0,version=0)
    query('edit',3,start=2,end=5,text='𐐷')
    all_coords(initial[:2]+'𐐷'+initial[5:])
    r = rows(run('branch.py',write(trace,dict(initial=initial,commands=commands))))
    assert [x['result'] for x in r] == expected
    print(f'{len(expected)} independent CLI operations match a string oracle, including empty root, CRLF, combining and astral scalars')
    append = write(t/'bad.json',[dict(op='text'),dict(op='position',at=True)])
    original = digest(archive),digest(dog)
    p = run('branch.py',archive,'--append',append,'--save',archive,'--export',dog,rc=1)
    assert original == (digest(archive),digest(dog)) and len(rows(p)) == 1
    print(f'failed appended boolean coordinate preserves both output files, stderr={p.stderr.strip()!r}, stdout_rows=1')
    extra = t/'append.json'
    extra.write_bytes((PRODUCT/'reopen.json').read_bytes())
    p = run('branch.py',archive,'--append',extra,'--save',extra)
    assert isinstance(json.loads(extra.read_text()),dict)
    p = run('branch.py',archive,'--append',extra,rc=1)
    print(f'--save can overwrite its own --append input with a different schema, then retry fails: {p.stderr.strip()}')
    duplicate = t/'duplicate.json'
    duplicate.write_text('{"initial":"first","initial":"last","commands":[{"op":"text"}]}')
    assert rows(run('branch.py',duplicate))[0]['result'] == 'last'
    print('duplicate initial key silently selects the last value')

def lexicon(t):
    known = json.loads(run('lexicon.mjs','query','--lexicon','examples/studio.tsv','--word','slp','--radius',1,'--limit',1,'--trace').stdout)
    assert [(h['term'],h['rank'],h['tieSize']) for h in known['matches']] == [('slip',1,2),('slop',1,2)]
    assert (known['stats']['visitedPivots'],known['stats']['uniqueTerms']) == (6,18)
    print('studio normal path: tie expands limit 1 to 2 and visits 6/18')
    words = t/'independent.tsv'
    words.write_bytes(('\ufeffcafe\u0301\t7\rcafé\t2\r\n👩🏽\u200d🔬\t9\n👩🏻\u200d🔬\t9\n🇺🇳\t0\nx\t0\n−x\t0\n').encode())
    model = t/'index.json'
    run('lexicon.mjs','build','--lexicon',words,'--output',model)
    head = ['lexicon.mjs','query']
    tail = ['--word','👨🏽\u200d🔬','--radius','1','--limit','1','--trace']
    direct = run(*head,'--lexicon',words,*tail)
    replay = run(*head,'--index','-',*tail,stdin=model.read_bytes().decode())
    assert direct.stdout == replay.stdout
    e = json.loads(direct.stdout)
    assert len(e['matches']) == 2 and all(x['distance']==1 and x['edits']==[{'op':'replace','at':0,'from':'👨🏽\u200d🔬','to':x['term']}] for x in e['matches'])
    accent = json.loads(run(*head,'--index',model,'--word','café','--radius','0').stdout)['matches'][0]
    assert accent['frequency'] == 9 and len(accent['aliases']) == 2
    print('mixed line endings, BOM, NFC alias counts, emoji one-grapheme witnesses and stdin snapshot round trip verified')
    p = run('lexicon.mjs','batch','--index',model,'--queries','-',stdin='{"word":"café","radius":0}\n{"word":"\\ud800","radius":0}\n',rc=2)
    assert not p.stdout and 'query line 2' in p.stderr
    oversum = run(*head,'--lexicon','-','--word','a','--radius','0',stdin=b'a\t9007199254740991\na\t1\n',rc=2)
    assert not oversum.stdout and b'combined frequency' in oversum.stderr
    prior = digest(model)
    p = run('lexicon.mjs','build','--lexicon',words,'--output',model,rc=2)
    assert digest(model)==prior
    print('batch rejects unpaired surrogate with zero stdout, TSV rejects overflow, second build preserves snapshot')
    duplicate = run('lexicon.mjs','batch','--index',model,'--queries','-',stdin='{"word":"café","radius":0,"radius":1}\n')
    assert rows(duplicate)[0]['query']['radius']==1
    print('duplicate radius in JSONL silently chooses last value while unknown fields reject')
    stress = ''.join(f'{chr(i)}\t1\n' for i in range(0x4E00,0x4E00+512))
    r = json.loads(run(*head,'--lexicon','-','--word','\u2602','--radius','0',stdin=stress).stdout)
    assert r['stats']['visitedPivots'] == 512 and r['matches'] == []
    print('512 equidistant one-grapheme Han terms cause a 512-visit chain at radius zero, with no matches')

def umbra(t):
    ns = {'s':'http://www.w3.org/2000/svg'}
    baseline = t/'base'
    p = run('umbra.py','render','examples/bellwether.json','--out',baseline)
    print(p.stdout.strip())
    for export in ('loop.svg','contact.svg'):
        assert (baseline/export).read_bytes()==(PRODUCT/'demo'/export).read_bytes()
    score = json.loads((PRODUCT/'examples/minimal.json').read_text())
    proposed = t/'score.json'
    out = t/'revised'
    run('umbra.py','validate',write(proposed,score))
    run('umbra.py','render',proposed,'--out',out)
    orig = ET.parse(out/'loop.svg')
    score['occluders'][1]['keys'][0]['position'][2] = 3
    run('umbra.py','render',write(proposed,score),'--out',out)
    revised = ET.parse(out/'loop.svg')
    def transforms(doc, name):
        return [(a.get('type'), a.get('values').split(';')) for a in
                doc.findall(f'.//s:g[@id="shadow-{name}"]//s:animateTransform',ns)]
    assert transforms(orig,'far') == transforms(revised,'far')
    assert transforms(orig,'near')[1][1][0] == '2'
    assert abs(float(transforms(revised,'near')[1][1][0])-10/3)<1e-10
    print('depth edit changes near scale 2→10/3 and leaves all far transforms byte-identical')
    before = [digest(out/x) for x in ('loop.svg','contact.svg')]
    score['occluders'][1]['keys'][0]['position'][2] = -1
    p = run('umbra.py','render',write(proposed,score),'--out',out,rc=2)
    assert [digest(out/x) for x in ('loop.svg','contact.svg')]==before and "occluder 'near' at 0s" in p.stderr
    print('invalid plane leaves both existing exports intact:',p.stderr.strip())
    score['occluders'][1]['keys'][0]['position'][2] = 3
    score['occluders'][1]['points'] = [[0,0],[5,4],[0,4],[4,0]]
    run('umbra.py','validate',write(proposed,score))
    print('validate accepts self-crossing nonzero-signed-area cutout despite simple-polygon guidance')
    stress = {
        'version':1,'title':'Interpolation stress','duration':1,'fps':4,
        'screen':{'width':500,'height':500,'z':64},
        'lamp':[{'t':0,'position':[250,250,0]}],
        'occluders':[{'id':'test','keys':[{'t':0,'position':[250,250,1]},{'t':.24,'position':[250,250,10]}],
                      'points':[[-2,-2],[2,-2],[2,2],[-2,2]]}],
        'frames':[0,.5],
    }
    run('umbra.py','render',write(proposed,stress),'--out',out)
    data = ET.parse(out/'loop.svg')
    scale = data.find('.//s:animateTransform[@type="scale"]',ns)
    elapsed = [float(x) for x in scale.get('keyTimes').split(';')]
    scales = [float(x) for x in scale.get('values').split(';')]
    assert elapsed[:2]==[0,.24] and scales[:2]==[64,6.4]
    from playwright.sync_api import sync_playwright
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet,directory=t)) as server, sync_playwright() as p:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        browser = p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        page = browser.new_page(viewport={'width':1496,'height':842})
        def load(path):
            page.goto(f'http://127.0.0.1:{server.server_port}/{path.relative_to(t)}',timeout=8000)
        load(out/'loop.svg')
        page.evaluate('document.documentElement.pauseAnimations()')
        s = page.evaluate("""t => { document.documentElement.setCurrentTime(t);
            return document.querySelector('#shadow-test polygon').getCTM().a }""",.12)
        expected=64/(1+(10-1)*.12/.24)
        assert abs(s-35.2)<.001 and abs(s-expected)>20
        load(baseline/'loop.svg')
        matrices=page.evaluate("""() => { const svg=document.documentElement; svg.pauseAnimations();
            function transforms(t) { svg.setCurrentTime(t); return [...svg.querySelectorAll('g[id^=shadow-] polygon')].map(p => {
                let m=p.getCTM(); return [m.a,m.b,m.c,m.d,m.e,m.f]}) }
            return [0,1.35,2.62,4.1,5.35,6.75,8,7.999,8.001].map(transforms) }""")
        assert matrices[0]==matrices[6] and matrices[2]!=matrices[3]
        d=max(abs(a-b) for j in range(2) for a,b in zip(matrices[7][j],matrices[8][j]))
        page.emulate_media(reduced_motion='reduce')
        rest=page.evaluate("""() => [getComputedStyle(document.querySelector('.moving')).display,
                                      getComputedStyle(document.querySelector('.resting')).display]""")
        assert rest==['none','inline']
        load(baseline/'contact.svg')
        panels=page.evaluate("""() => [...document.documentElement.querySelectorAll(':scope > svg')].map(tile => {
            const inverse=tile.getScreenCTM().inverse();
            return [...tile.querySelectorAll('g g polygon')].map(poly => {
                const m=inverse.multiply(poly.getScreenCTM());
                return [m.a,m.b,m.c,m.d,m.e,m.f];
            })
        })""")
        still_delta=max(abs(a-b) for live,still in zip(matrices[:6],panels)
                        for l,p in zip(live,still) for a,b in zip(l,p))
        assert still_delta < .0005
        browser.close()
    print(f'Chromium: exact seam equal, ±1 ms max delta {d:.6f}, reduced motion CSS {rest}, max still mismatch {still_delta:.6f}')
    print(f'Accepted fps 4 stress: at 0.12 s browser scale={s:.6f}, analytical scale={expected:.6f}, error={(s/expected-1)*100:.2f}%')

def palette(t):
    from PIL import Image
    import numpy as np
    ref='examples/art/ember-observatory.png'
    close='examples/art/wharflight.png'
    far='examples/art/glass-reef.png'
    initial, edited, model, reopened = [t/x for x in ['initial.json','edit.json','refit.json','reopened.png']]
    run('palette.py','train',ref,'-k',8,'--lock','#FFBF67','-o',initial)
    p=run('palette.py','inspect',initial)
    assert '#FFBF67  locked' in p.stdout
    run('palette.py','edit',initial,'--set','2:#101826','--lock-slot','2','-o',edited)
    run('palette.py','refit',ref,edited,'-o',model)
    run('palette.py','apply',model,close,'-o',reopened)
    palette=json.loads(model.read_text())['swatches']
    assert palette[:2]==[dict(rgb=[255,191,103],locked=True),dict(rgb=[16,24,38],locked=True)]
    with Image.open(reopened) as im:
        assert im.mode=='P' and im.getpalette()[:6]==[255,191,103,16,24,38]
        print('fresh train → edit → refit → reopen produced exact locked PLTE colors')
    for target,label in [(close,'close'),(far,'far')]:
        directory=t/label
        run('palette.py','compare',model,target,'-o',directory)
        report=json.loads((directory/'report.json').read_text())
        scores=[]
        with Image.open(PRODUCT/target) as i:
            src=np.asarray(i.convert('RGB'),dtype=np.int32)
        for k in ['transfer','fixed_rgb_grid','pillow_median_cut']:
            r=report['results'][k]
            with Image.open(directory/r['file']) as i:
                dest=np.asarray(i.convert('RGB'),dtype=np.int32)
            error=int(np.sum((src-dest)**2,dtype=np.int64))
            assert error==r['rgb_sse']
            scores.append(error)
        print(f'{label} emitted RGB SSE independently summed: transfer/grid/median-cut={scores}')
    assert reopened.read_bytes()==(t/'close'/'transfer.png').read_bytes()
    alpha=t/'alpha.png'
    Image.new('RGBA',(2,3),(0,0,0,254)).save(alpha)
    before=digest(reopened)
    p=run('palette.py','apply',model,alpha,'-o',reopened,rc=2)
    assert 'flatten transparency' in p.stderr and digest(reopened)==before
    linked=t/'hardlink.png'
    copied=t/'target.png'
    copied.write_bytes((PRODUCT/close).read_bytes())
    linked.hardlink_to(copied)
    p=run('palette.py','apply',model,copied,'-o',linked,rc=2)
    assert 'aliases an input' in p.stderr
    print('transparent pixel and target hardlink rejected; previous PNG unchanged')
    src=t/'black.png'
    Image.new('RGB',(2,3),(0,0,0)).save(src)
    maxpath=t/'max.json'
    locks=[[i,0,0] for i in range(256)]
    run('palette.py','train',src,'-k',256,*[x for lock in locks for x in ('--lock', '#%02X%02X%02X'%tuple(lock))],'-o',maxpath)
    img=t/'all.png'
    im=Image.new('RGB',(16,16))
    im.putdata([tuple(color) for color in locks])
    im.save(img)
    output=t/'max.png'
    run('palette.py','apply',maxpath,img,'-o',output)
    with Image.open(output) as png:
        assert set(png.get_flattened_data())==set(range(256)) and png.getpalette()==sum(locks,[])
    print('all 256 locked palette slots round trip in PLTE; pixel index 255 works')
    modeldata=json.loads(model.read_text())
    modeldata['training']['winning_attempt']=1
    modeldata['training']['sse']=modeldata['training']['attempts'][0]['sse']
    modeldata['training']['attempts'][0]['sse']+=1234
    modeldata['training']['sse']+=1234
    modeldata['training']['attempts'][0]['codebook_size']=len(modeldata['swatches'])
    p=run('palette.py','inspect',write(t/'forged.json',modeldata))
    assert f"RGB SSE {modeldata['training']['sse']:,} · attempt 1" in p.stdout
    min_sse=min(x['sse'] for x in modeldata['training']['attempts'])
    print(f'manually inconsistent provenance accepted: claimed winning SSE {modeldata["training"]["sse"]}, minimum recorded SSE {min_sse}')

with tempfile.TemporaryDirectory(prefix=f'atlas-p{P}-') as d:
    {11:branch,12:lexicon,15:umbra,16:palette}[P](Path(d))
