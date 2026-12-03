"""From a frozen project root: python /path/to/replay.py FRESH_OUTPUT_DIR"""
from pathlib import Path
import json, subprocess, sys, re, fitz, hashlib
from playwright.sync_api import sync_playwright

out=Path(sys.argv[1]).resolve();out.mkdir()
def run(*cmd, expected=0, quiet=False):
    p=subprocess.run(cmd,text=True,capture_output=True)
    if not quiet:print('$', *cmd, 'exit',p.returncode, (p.stdout+p.stderr).strip())
    assert p.returncode==expected, p.stderr
    return p.stdout
def cli(*args,**kw):return run(sys.executable,'relay.py',*args,**kw)
demo=out/'demo'
run(sys.executable,'examples/rehearse.py',demo)
cli('merge','examples/baseline.json',out/'opposite.json','examples/nell.json','examples/kit.json','examples/nell.json',quiet=True)
entry=json.loads((out/'opposite.json').read_text())
print('permuted + duplicate packets equal original sorted packets',entry['packets']==json.loads((demo/'session.json').read_text())['packets'])
base=demo/'edition/baseline.json'
draft=out/'long.json'; sess=out/'proof.json'
cli('deal',base,draft,'--author','River','--parts','I','II','III')
packet=json.loads(draft.read_text())
for j,(k,line) in enumerate(packet['entries'].items(),start=1):
    packet['entries'][k]=f'Proofmark{j:02} by the ferry, under the window where we used to wave before the first boat departed. '+line
draft.write_text(json.dumps(packet,ensure_ascii=False,indent=2))
cli('merge',base,sess,draft)
cli('resolve',sess,'I.1','--editor','Review','--text','We heard a doorbell.')
assert '末词应为 bell' in cli('status',sess)
cli('publish',sess,out/'blocked',expected=2)
cli('undo',sess);cli('publish',sess,out/'print')
cli('publish',out/'print/session.json',out/'reopened')
for f in (out/'print').iterdir():
    assert f.read_bytes()==(out/'reopened'/f.name).read_bytes()
    print('reopen byte-equal',f.name,hashlib.sha256(f.read_bytes()).hexdigest())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport=dict(width=390,height=844))
    for edition,label in ((demo/'edition','default'),(out/'print','long')):
        p.set_content((edition/'reading.html').read_text());p.evaluate('document.fonts.ready')
        print(label, 'phone width/body width',p.evaluate('[innerWidth,document.body.scrollWidth]'),'visible verse paragraphs',p.locator('section p').count())
        p.pdf(path=out/(label+'.pdf'),prefer_css_page_size=True,print_background=True,display_header_footer=False)
        with fitz.open(out/(label+'.pdf')) as pdf:
            print(label,'A5 print pages',len(pdf))
            for i,page in enumerate(pdf):
                text=page.get_text()
                footer=re.findall(r'\d+\s*/\s*\d+',text)
                markers=re.findall(r'Proofmark\d+',text)
                print('physical page',i+1,'folio',footer,'markers',markers,'last line',text.rstrip().splitlines()[-1])
            if label=='long':
                allmarkers=re.findall(r'Proofmark\d+',''.join(page.get_text() for page in pdf))
                assert len(allmarkers)==len(set(allmarkers))==18
                pdf[-1].get_pixmap(matrix=fitz.Matrix(1.1,1.1)).save(out/'last-page.png')
    b.close()
