"""Smoke-test published CLI entry points and load the five web releases from an isolated archive."""
from pathlib import Path
import tempfile, subprocess, os, json, threading, functools, http.server, hashlib, sys
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parent;root=base.parents[2]
rows=json.loads((base/'selection.json').read_text())
head=subprocess.check_output(['git','rev-parse',sys.argv[1] if len(sys.argv)>1 else 'HEAD'],cwd=root,text=True).strip()
cmds={
'P01':['run.py','examples/bench.json'],'P02':['rank_measure.py','examples/abalone_weight.json'],
'P03':['tandem.py','examples/print-shop.json'],'P04':['orbit.py','examples/trace.json'],
'P05':['gears.py','plan','examples/shaft-window.json','--mode','compound'],
'P06':['ruler.py','examples/bench.csv'],'P07':['crossing.py','examples/published.csv','--center-bound-arcmin','5'],
'P13':['rotor.py','examples/fixture.json','--leave-one-out'],'P14':['packets.py','replay','--bound','examples/relay-model.json','examples/relay-window.bound.pp'],
'P15':['verify.py','66990992482109972239851690247','examples/chain-proof.json'],'P16':['audit.py','examples/hem.json','examples/hem.receipt.json','examples/hem.proof.json']}
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
out={}
with tempfile.TemporaryDirectory() as td:
    wd=Path(td); archive=wd/'batch.tar'
    subprocess.run(['git','archive',head,'--output',str(archive),'--',*[r['project_path'] for r in rows]],cwd=root,check=True)
    subprocess.run(['tar','-xf',archive,'-C',wd],check=True)
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=wd))
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        for row in rows:
            slot=row['slot'];d=wd/row['project_path']
            if slot in cmds:
                args=['python3','-B',*cmds[slot]];r=subprocess.run(args,cwd=d,capture_output=True,timeout=100,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'})
                assert r.returncode==0,(slot,r.stderr[-400:])
                out[slot]={'command':args,'return_code':r.returncode,'stdout_length':len(r.stdout),'stdout_sha256':hashlib.sha256(r.stdout).hexdigest(),'stdout_excerpt':r.stdout.decode()[:600]}
            else:
                page=browser.new_page(viewport={'width':390,'height':844}); errors=[]
                page.on('pageerror',lambda err: errors.append(str(err)))
                resp=page.goto(f'http://127.0.0.1:{srv.server_port}/{d.name}/');page.wait_for_load_state('networkidle')
                assert resp.status==200 and page.locator('button').count()>=2 and (page.title() or page.locator('h1').count()) and not errors
                out[slot]={'route':d.name+'/','http_status':resp.status,'title':page.title(),'interactive_buttons':page.locator('button').count(),'page_errors':errors,'browser_version':browser.version}
                page.close()
        browser.close()
    srv.shutdown()
print(json.dumps({'archived_commit':head,'scope':'Isolated git archive of the 16 project directories. CLI entry points and web loads from project subpaths. Core interactions and independent experiments are recorded separately under reviews.','results':out},ensure_ascii=False,indent=2))

