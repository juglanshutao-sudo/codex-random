from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from hashlib import sha256
import json
import math
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parents[1] / 'release-products'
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
    separate_save = t / 'prior-save.json'
    separate_save.write_bytes(archive.read_bytes())
    original = digest(separate_save), digest(dog)
    p = run('branch.py',archive,'--append',append,'--save',separate_save,'--export',dog,rc=1)
    assert original == (digest(separate_save),digest(dog)) and len(rows(p)) == 1
    print(f'failed appended boolean preserves both outputs, stderr={p.stderr.strip()!r}, stdout_rows=1')
    extra = t/'append.json'
    extra.write_bytes((PRODUCT/'reopen.json').read_bytes())
    hard, sym = t/'hard.json', t/'symbolic.json'
    hard.hardlink_to(extra)
    sym.symlink_to(extra)
    archive_hash, extra_hash = digest(archive), digest(extra)
    for option in ('--save','--export'):
        for dest in (archive,extra,hard,sym):
            p=run('branch.py',archive,'--append',extra,option,dest,rc=1)
            assert not p.stdout and 'output must differ from each input file' in p.stderr
    p = run('branch.py',archive,'--save',hard,'--export',sym,rc=1)
    assert not p.stdout and 'save and export paths must differ' in p.stderr
    assert (digest(archive),digest(extra))==(archive_hash,extra_hash)
    print('direct path/hardlink/symlink input and output collisions reject before stdout and preserve prior bytes')
    duplicate = t/'duplicate.json'
    for data in [
        '{"initial":"first","initial":"last","commands":[]}',
        '{"initial":"ok","commands":[{"op":"text","op":"graph"}]}',
    ]:
        duplicate.write_text(data)
        p = run('branch.py',duplicate,rc=1)
        assert not p.stdout and 'duplicate JSON field' in p.stderr
    print('duplicate JSON keys reject at root and in commands')
    letters = ('a','😀','\n','\u0301','\r')
    suffix = ''.join(letters[i % len(letters)] for i in range(261))
    edits = [dict(op='edit',start=i,end=i,text=c) for i,c in enumerate(suffix)]
    compact = write(t/'compact.json',dict(initial='',commands=edits+[dict(op='graph')]))
    out = t/'compacted.txt'
    r=rows(run('branch.py',compact,'--export',out))
    assert out.read_bytes()==suffix.encode()
    actual=r[-1]['result']
    assert [(actual[i]['pieces'],actual[i]['size']) for i in (63,64,65,128,261)]==[(1,63),(1,64),(2,65),(2,128),(5,261)]
    branch_save=t/'forked.json'
    fork = [
       dict(op='checkout',version=63),
       dict(op='edit',start=63,end=63,text='犬'),
       dict(op='text'),
       dict(op='checkout',version=64),
       dict(op='text'),
       dict(op='checkout',version=261),
       dict(op='text'),
    ]
    prior=rows(run('branch.py',compact,'--append',write(t/'fork.json',fork),'--save',branch_save))
    again=rows(run('branch.py',branch_save))
    assert prior==again[-7:]
    assert [x['result'] for x in prior if isinstance(x['result'],str)]==[suffix[:63]+'犬',suffix[:64],suffix]
    print('261-scalar sequential edit trace has 5 pieces; versions 63/64/65 retained across save and sibling fork')
    print(run('measure.py').stdout.strip())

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
    for duplicate in [
        '{"word":"café","radius":0,"radius":1}',
        r'{"word":"café","radius":0,"rad\u0069us":1}',
    ]:
        p=run('lexicon.mjs','batch','--index',model,'--queries','-',stdin='{"word":"café","radius":0}\n'+duplicate+'\n',rc=2)
        assert not p.stdout and 'query line 2 has duplicate field "radius"' in p.stderr
    unusual='}:["radius"'
    p=run('lexicon.mjs','batch','--index',model,'--queries','-',stdin=json.dumps(dict(word=unusual,radius=0)))
    assert rows(p)[0]['query']['word']==unusual
    print('duplicate radius, including an escaped key spelling, rejects the whole batch; punctuation in value is not confused with a key')
    stress = ''.join(f'{chr(i)}\t1\n' for i in range(0x4E00,0x4E00+512))
    for radius,word,expect in [(0,'☂',0),(0,chr(0x4E00+511),1),(1,'☂',512),(1,'☂☂',0)]:
        def query(*extra):
            return json.loads(run(*head,'--lexicon','-','--word',word,'--radius',radius,'--limit',1,*extra,stdin=stress).stdout)
        direct=query()
        traced=query('--trace')
        assert direct['matches']==traced['matches'] and len(direct['matches'])==expect
        assert traced['stats']['visitedPivots']==512
        if radius==0:
            assert (direct['stats']['strategy'], direct['stats']['visitedPivots'], direct['stats']['bypassedPivots'])==('exact-lookup',0,512)
        else:
            assert direct['stats']['visitedPivots']==512
        print(f'Han radius={radius} clusters={direct["query"]["graphemes"]} matches={expect} default/traced visits={direct["stats"]["visitedPivots"]}/512')
    chinese='cafe\u0301'
    direct=json.loads(run(*head,'--index',model,'--word',chinese,'--radius','0').stdout)
    traced=json.loads(run(*head,'--index',model,'--word',chinese,'--radius','0','--trace').stdout)
    assert direct['matches']==traced['matches'] and direct['matches'][0]['frequency']==9
    print('decomposed radius-zero lookup from snapshot matches traced canonical/alias result')
    snapshot=model.read_text().replace('"frequency":', '"frequency": -1, "frequency":', 1)
    p=run(*head,'--index','-','--word','café','--radius','0',stdin=snapshot)
    assert json.loads(p.stdout)['matches'][0]['frequency']==9
    print('duplicate snapshot field still uses its last value; current strict duplicate rule applies to JSONL requests')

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
    p=run('umbra.py','render',write(proposed,score),'--out',out,rc=2)
    assert 'edges 1 and 3 cross or touch' in p.stderr and [digest(out/x) for x in ('loop.svg','contact.svg')]==before
    print('replayed crossing-polygon case rejects with edge numbers and preserves both outputs:',p.stderr.strip())
    stress = {
        'version':1,'title':'Interpolation stress','duration':1,'fps':4,
        'screen':{'width':500,'height':500,'z':64},
        'lamp':[{'t':0,'position':[250,250,0]}],
        'occluders':[{'id':'test','keys':[{'t':0,'position':[250,250,1]},{'t':.24,'position':[250,250,10]}],
                      'points':[[-2,-2],[2,-2],[2,2],[-2,2]]}],
        'frames':[0,.5],
    }
    ramp = t/'ramp'
    p=run('umbra.py','render',write(proposed,stress),'--out',ramp)
    bound_line=next(x for x in p.stdout.splitlines() if x.startswith('Projection bound'))
    print('Old stress case:',bound_line)
    match=re.fullmatch(r'Projection bound (\S+) px \(tolerance 0.5 px\), (\d+) adaptive samples',bound_line)
    assert match and float(match[1])<=.5 and int(match[2])>0
    data = ET.parse(ramp/'loop.svg')
    scale = data.find('.//s:animateTransform[@type="scale"]',ns)
    elapsed = [float(x) for x in scale.get('keyTimes').split(';')]
    assert .24 in elapsed and len(elapsed)==6+int(match[2])
    moving = {
        'version':1,'title':'Asynchronous tracks','duration':1,'fps':4,'tolerance_px':.2,
        'screen':{'width':500,'height':500,'z':64},
        'lamp':[{'t':0,'position':[249,250,0]},{'t':.19,'position':[251,248,1]}],
        'occluders':[{'id':'test','keys':[
            {'t':0,'position':[252,249,2], 'angle':350, 'scale':1.25},
            {'t':.23,'position':[253,253,10], 'angle':50,'scale':.75}],
            'points':[[-3,-8],[7,-4],[2,9],[-5,4]]}],
        'frames':[.12,.67],
    }
    combo=t/'combo'
    p=run('umbra.py','render',write(proposed,moving),'--out',combo)
    print('Asynchronous tracks:',next(x for x in p.stdout.splitlines() if x.startswith('Projection bound')))
    assert 'tolerance 0.2 px' in p.stdout
    from playwright.sync_api import sync_playwright
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass
    def interp(a,b,k,t):
        u=t/k if t<=k else (1-t)/(1-k)
        return tuple(x+(y-x)*u for x,y in zip(a,b))
    def reference(shot,t):
        if shot is stress:
            return 250,250,64/interp((1,),(10,),.24,t)[0],0
        lx,ly,lz=interp((249,250,0),(251,248,1),.19,t)
        bx,by,bz,s,angle=interp((252,249,2,1.25,350),(253,253,10,.75,410),.23,t)
        magnification=(64-lz)/(bz-lz)
        return lx+magnification*(bx-lx),ly+magnification*(by-ly),s*magnification,math.radians(angle)
    def vertex_gap(m,point,ideal):
        a,b,c,d,x,y=m
        u,v=point
        ex,ey,s,angle=ideal
        co,si=math.cos(angle),math.sin(angle)
        return math.hypot(a*u+c*v+x-(ex+s*(co*u-si*v)),b*u+d*v+y-(ey+s*(si*u+co*v)))
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet,directory=t)) as server, sync_playwright() as p:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        browser = p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        page = browser.new_page(viewport={'width':1496,'height':842})
        def load(path):
            page.goto(f'http://127.0.0.1:{server.server_port}/{path.relative_to(t)}',timeout=8000)
        def sample_grid(path,times):
            load(path)
            return page.evaluate("""times => {
                const svg=document.documentElement;
                const poly=svg.querySelector('#shadow-test polygon');
                svg.pauseAnimations();
                return times.map(t => {
                    svg.setCurrentTime(t);
                    const m=poly.getCTM();
                    return [m.a,m.b,m.c,m.d,m.e,m.f];
                })
            }""",times)
        for label,scene,folder,tolerance in [('ramp',stress,ramp,.5),('async',moving,combo,.2)]:
            times=[i/1000 for i in range(1001)]
            grid=sample_grid(folder/'loop.svg',times)
            error=max(vertex_gap(m,point,reference(scene,t0)) for t0,m in zip(times,grid)
                      for point in scene['occluders'][0]['points'])
            assert error < tolerance + .001, (label,error,tolerance)
            print(f'Chromium {label}: 1,001 times, maximum observed vertex error {error:.6f} px')
            if scene is stress:
                s=grid[120][0]
                assert abs(s-64/5.5)<.002
                print(f'Chromium ramp 0.12s scale {s:.6f}, exact {64/5.5:.6f}')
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
    print(f'Bellwether Chromium: exact seam equal, ±1 ms max delta {d:.6f}, reduced motion CSS {rest}, max still mismatch {still_delta:.6f}')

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
    p=run('palette.py','inspect',write(t/'forged.json',modeldata),rc=2)
    min_sse=min(x['sse'] for x in modeldata['training']['attempts'])
    assert 'winner' in p.stderr.lower() or 'winning' in p.stderr.lower()
    print(f'inconsistent winning SSE {modeldata["training"]["sse"]} vs recorded minimum {min_sse} rejected')
    lab, lab_edit, lab_refit, lab_out, lab_reference, back_rgb = [
        t/x for x in ['lab.json','lab-edit.json','lab-refit.json','lab-applied.png','lab-reference.png','back-rgb.json']
    ]
    run('palette.py','train',ref,'-k',8,'--distance','lab','--lock','#FFBF67','-o',lab)
    run('palette.py','edit',lab,'--set','2:#101826','--lock-slot','2','-o',lab_edit)
    run('palette.py','refit',ref,lab_edit,'-o',lab_refit)
    refit=json.loads(lab_refit.read_text())
    assert refit['schema_version']==2 and refit['distance']=='lab' and refit['swatches'][:2]==palette[:2]
    run('palette.py','apply',lab_refit,close,'-o',lab_out)
    run('palette.py','apply',lab_refit,ref,'-o',lab_reference)
    run('palette.py','refit',ref,lab_refit,'--distance','rgb','-o',back_rgb)
    switched=json.loads(back_rgb.read_text())
    assert switched['schema_version']==1 and 'distance' not in switched and switched['swatches'][:2]==palette[:2]
    assert switched==json.loads(model.read_text())
    def lab_coordinates(rgb):
        r,g,b=(x/255 for x in rgb)
        r,g,b=(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in (r,g,b))
        x=(.4124564*r+.3575761*g+.1804375*b)/.95047
        y=.2126729*r+.7151522*g+.0721750*b
        z=(.0193339*r+.1191920*g+.9503041*b)/1.08883
        d=6/29
        x,y,z=(math.cbrt(w) if w>d**3 else w/(3*d*d)+4/29 for w in (x,y,z))
        return (116*y-16,500*(x-y),200*(y-z))
    def fixed(rgb):
        return tuple(round(q*256) for q in lab_coordinates(rgb))
    def sse(a,b):
        return sum((x-y)**2 for x,y in zip(a,b))
    from functools import lru_cache
    centers=[fixed(x['rgb']) for x in refit['swatches']]
    @lru_cache(maxsize=None)
    def measure_color(color):
        errors=[sse(fixed(color),swatch) for swatch in centers]
        k=min(range(len(centers)),key=errors.__getitem__)
        return k,errors[k]
    for source,outfile,training in [(ref,lab_reference,True),(close,lab_out,False)]:
        with Image.open(PRODUCT/source) as original, Image.open(outfile) as output:
            assert output.mode=='P' and output.getpalette()[:6]==[255,191,103,16,24,38]
            exact=[measure_color(c) for c in original.convert('RGB').get_flattened_data()]
            assert [i for i,_ in exact]==list(output.get_flattened_data())
            if training:
                emitted_sse=sum(e for _,e in exact)
                assert emitted_sse==refit['training']['sse']
                print(f'independent scalar Lab nearest-index map and training fixed-point SSE match every pixel: {emitted_sse}')
    print('train/edit/refit/reopen retained schema 2 mode and exact PLTE locks; explicit RGB restores schema 1')
    monochrome=t/'blue.png'
    Image.new('RGB',(4,3),(0,0,255)).save(monochrome)
    for mode,expected in [('rgb',0),('lab',1)]:
        m=t/f'tie-{mode}.json'
        o=t/f'tie-{mode}.png'
        run('palette.py','train',monochrome,'-k',2,'--distance',mode,'--lock','#00FF00','--lock','#FF0000','-o',m)
        run('palette.py','apply',m,monochrome,'-o',o)
        with Image.open(o) as output:
            assert set(output.get_flattened_data())=={expected}
    print('blue synthetic probe maps to green under equal RGB distance and to red under Lab')

with tempfile.TemporaryDirectory(prefix=f'atlas-p{P}-') as d:
    {11:branch,12:lexicon,15:umbra,16:palette}[P](Path(d))
