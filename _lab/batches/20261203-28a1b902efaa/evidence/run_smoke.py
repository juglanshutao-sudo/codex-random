"""Run the 16 registered entry points from isolated copies.

From the repository root: python _lab/batches/20261203-28a1b902efaa/evidence/run_smoke.py --repo . --output /tmp/smoke.json
Needs project runtime dependencies, Git with the reviewed commits, Playwright, and a local Chromium executable.
Requires localhost HTTP for P09/P12. Pass --slots P08 P13 to run only named projects.
"""
import argparse
import csv
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import socket
import subprocess
import tempfile
import time
from urllib.parse import urlsplit, unquote

BATCH = '20261203-28a1b902efaa'
WEB = {'P09','P12'}
# Supplied by the coordinator while these snapshots awaited metadata refresh.
FREEZES = {
    'P08':'366c02388968d747db0f9d2b188e2ebea8c6f545',
    'P13':'366c02388968d747db0f9d2b188e2ebea8c6f545',
    'P14':'7c436e80aae7ba2f32396b3665d75487a0a76359',
}



AUDIT_HOOK = r'''import os
import sys

_root = os.environ.get('BATCH_SMOKE_ROOT', '') + '/'
_trace = os.environ.get('BATCH_SMOKE_TRACE')
_seen = set()

def _capture(event, args):
    if event == 'exec':
        fname=args[0].co_filename
        if not fname.startswith('<'):
            absolute = os.path.abspath(fname)
            if absolute.startswith(_root):
                relative = absolute[len(_root):]
                if relative not in _seen and os.path.isfile(absolute):
                    _seen.add(relative)
                    with open(_trace, 'a') as log:
                        log.write(relative+'\n')

if _trace:
    sys.addaudithook(_capture)
'''


def utc():
    return datetime.now(timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')


def browser(p, pkg, env, entry, slot):
    from playwright.sync_api import sync_playwright
    errors, served = [], {}
    port = 8000
    # Both projects register the same port; this script runs them sequentially.
    with socket.socket() as sock:
        try:
            sock.bind(('127.0.0.1',port))
        except OSError:
            sock.bind(('127.0.0.1',0))
            port=sock.getsockname()[1]
    actual=entry.replace(' 8000 ',f' {port} ')
    log=(pkg/'server.log').open('w')
    proc=subprocess.Popen(shlex.split(actual),cwd=p,stdout=log,stderr=log,env=env)
    summary={}
    try:
        with sync_playwright() as pw:
            br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
            page=br.new_page(viewport={'width':1280,'height':850})
            def on_response(response):
                url=urlsplit(response.url)
                if url.hostname=='127.0.0.1' and url.port==port:
                    name=unquote(url.path.strip('/')) or 'index.html'
                    f=(p/name).resolve()
                    if f.is_relative_to(p) and f.is_file():
                        served[name]=response.status
            page.on('response',on_response)
            page.on('pageerror',lambda err: errors.append(str(err)))
            response=page.goto(f'http://127.0.0.1:{port}/',wait_until='networkidle')
            assert response.status==200 and sha(response.body())==sha((p/'index.html').read_bytes())
            summary={'title':page.title(),'http_status':response.status,'chromium':br.version}
            if slot=='P09':
                page.locator('#mode').select_option('practice')
                status=page.locator('#matstatus'); before=status.inner_text()
                page.locator('#trigger').click()
                current=status.inner_text()
                page.locator('[data-qty="3"]').click()
                page.locator('[data-slot="1"]').click()
                hand=page.locator('#hands').inner_text()
                assert before!=current and '搭叠' in current and '持 3 只' in hand, [before,current,hand]
                summary.update(ready=before,after_start=current,hands_after_pickup=hand)
            else:
                before=page.locator('#folio').inner_text()
                page.locator('#address').fill('122211');page.locator('#address').press('Enter')
                readback=page.locator('#folio').inner_text()
                last=page.get_by_role('button',name=re.compile('第六行，后一叶'))
                last.click(); last.click()
                after=page.locator('#folio').inner_text()
                verse=page.locator('.verse').last.inner_text()
                assert readback=='122211' and after=='122213' and '月亮' in verse, [readback,after,verse]
                summary.update(initial=before,restored=readback,two_last_line_turns=after,last_line=verse)
            assert not errors, errors
            br.close()
    finally:
        proc.terminate()
        proc.wait(timeout=6);log.close()
    assert proc.returncode in (-signal.SIGTERM,0),proc.returncode
    assert all(v==200 for v in served.values()),served
    return dict(command=actual,exit_code=0,server_exit_code=proc.returncode,
                server_stop='intentional after browser assertions',browser_assertions=summary,page_errors=errors,
                local_served_status=served),set(served)


def compact(data):
    lines=data.decode('utf-8',errors='replace').strip().splitlines()
    text='\n'.join(lines)
    return text if len(text)<=1400 else text[:850]+'\n…\n'+text[-450:]


def run(source, root, scratch):
    original=json.loads((source/'project.json').read_text());slot=original['slot']
    holder=Path(tempfile.mkdtemp(prefix=slot+'-',dir=scratch))
    p=holder/source.name
    shutil.copytree(source,p,ignore=shutil.ignore_patterns('.git','__pycache__','.pytest_cache','node_modules'))
    meta=json.loads((p/'project.json').read_text());entry=meta['run']
    work=holder/'work';work.mkdir()
    hooks=scratch/'hooks'; trace=holder/'executed.txt'
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(work),
             MPLCONFIGDIR=str(work/'mpl'),XDG_CACHE_HOME=str(work/'cache'),
             PYTHONPATH=str(hooks)+os.pathsep+os.environ.get('PYTHONPATH',''),
             BATCH_SMOKE_ROOT=str(p),BATCH_SMOKE_TRACE=str(trace))
    rec=dict(slot=slot,project_id=meta['project_id'],project_path=source.name,
             meta_version=meta.get('version'),status_at_copy=meta.get('status'),
             metadata_sha256=sha((p/'project.json').read_bytes()),
             validated_commit_at_copy=meta.get('validated_commit'),
             readme_sha256=sha((p/'README.md').read_bytes()),started_utc=utc(),
             registered_command=entry,command=entry,exit_code=None)
    executed=set()
    try:
        if slot in WEB:
            binfo,executed=browser(p,holder,env,entry,slot);rec.update(binfo)
            rec['stdout_summary']=json.dumps(binfo['browser_assertions'],ensure_ascii=False)
        else:
            run=subprocess.run(['/bin/sh','-c',entry],cwd=p,env=env,capture_output=True,timeout=180)
            out,err=run.stdout,run.stderr
            (holder/'stdout.txt').write_bytes(out);(holder/'stderr.txt').write_bytes(err)
            rec.update(exit_code=run.returncode,stdout_summary=compact(out),stderr_summary=compact(err),
                       stdout_sha256=sha(out),stderr_sha256=sha(err))
            if entry.startswith('sh '):
                executed.add(shlex.split(entry)[1])
            if not trace.is_file():
                raise RuntimeError('no Python execution event trace for this CLI')
        rec['outcome']='passed' if rec['exit_code']==0 else 'failed'
    except Exception as exc:
        rec['outcome']='failed';rec['error']=f'{type(exc).__name__}: {exc}'
    if trace.is_file():
        executed.update(trace.read_text().splitlines())
    rec['executed_code_sha256']={rel:sha((p/rel).read_bytes()) for rel in sorted(executed)
                                 if Path(rel).suffix.lower() in ('.py','.sh','.js','.mjs','.html','.css') and (p/rel).is_file()}
    originals_current=all((source/r).is_file() and sha((source/r).read_bytes())==h for r,h in rec['executed_code_sha256'].items())
    declared_current=sha((source/'project.json').read_bytes())==rec['metadata_sha256']
    rec['copy_still_matches_at_finish']={'executed_files':originals_current,'metadata':declared_current}
    rec['repeat_when_updated']=(not str(meta.get('version')).lower().lstrip('v').startswith('3') or
                                not originals_current or not declared_current or rec['outcome']!='passed' or
                                'awaiting' in str(meta.get('status','')).lower())
    rec['ended_utc']=utc()
    for key in ('stdout_summary','stderr_summary','error'):
        if key in rec:
            rec[key]=rec[key].replace(str(p)+'/', './').replace(str(work)+'/', '../work/').replace(str(holder)+'/','../')
    return enrich(rec,root,holder)


def inspect_output(path):
    payload=path.read_bytes()
    result={'size':len(payload),'sha256':sha(payload)}
    if path.suffix=='.wav':
        with wave.open(str(path)) as w:
            result['audio']={'channels':w.getnchannels(),'sample_width_bytes':w.getsampwidth(),
                             'rate_hz':w.getframerate(),'frames':w.getnframes()}
    elif path.suffix=='.csv':
        with path.open(encoding='utf-8-sig',newline='') as f:
            rows=csv.reader(f)
            result['columns']=next(rows)
            result['data_rows']=sum(1 for row in rows if row)
    elif path.suffix=='.mid':
        result['midi_header_valid']=payload.startswith(b'MThd')
    return result


def enrich(row,root,holder):
    slot=row['slot']
    project=holder/row['project_path']
    registered=row.get('validated_commit_at_copy')
    commit=FREEZES.get(slot,registered)
    row['commit_binding']={'validated_commit_at_copy':registered,'compared_commit':commit,
                           'source':'coordinator freeze' if slot in FREEZES else 'project metadata',
                           'executed_files_match':None}
    if commit:
        keys=list(row['executed_code_sha256'])
        prefix=row['project_path']+'/'
        result=subprocess.run(['git','ls-tree','-z',commit,'--',*[prefix+k for k in keys]],
                              cwd=root,env=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0'),
                              capture_output=True)
        if result.returncode:
            row['commit_binding']['error']=result.stderr.decode().strip().replace(str(root),'[repository]')
        else:
            refs={}
            for entry in result.stdout.split(b'\0'):
                if entry:
                    fields,filename=entry.split(b'\t',1)
                    refs[filename.decode()[len(prefix):]]=fields.split()[2].decode()
            mismatch=[]
            for key in keys:
                b=(project/key).read_bytes()
                observed=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
                if refs.get(key)!=observed:
                    mismatch.append(key)
            row['commit_binding'].update(executed_files_match=not mismatch,mismatches=mismatch)
            if not mismatch and row['outcome']=='passed':
                # Later source changes need another pass; a pending metadata decision is recorded separately.
                row['repeat_when_updated']=not row['copy_still_matches_at_finish']['executed_files']
            if mismatch:
                row['repeat_when_updated']=True
    if slot=='P05':
        paths=list((project/'output'/'site').glob('*'))
    elif slot in ['P08','P11','P15']:
        tail={'P08':'result','P11':'audit','P15':'middle'}[slot]
        paths=[p for p in (holder/'work').rglob('*') if p.is_file() and p.parent.name==tail]
    else:
        paths=[]
    if paths:
        row['inspected_generated_artifacts']={p.name:inspect_output(p) for p in sorted(paths)}
    return row



def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path.cwd())
    parser.add_argument('--output',type=Path,help='write JSON here; stdout by default')
    parser.add_argument('--slots',nargs='+',choices=[f'P{i:02}' for i in range(1,17)])
    args=parser.parse_args()
    root=args.repo.resolve()
    selected=set(args.slots or [f'P{i:02}' for i in range(1,17)])
    sources={}
    for meta in sorted([*root.glob('*/project.json'),*root.glob('projects/*/project.json')]):
        m=json.loads(meta.read_text())
        if m.get('batch_id')!=BATCH or m.get('slot') not in selected:
            continue
        if m['slot'] in sources:
            parser.error(f"duplicate metadata for {m['slot']}")
        sources[m['slot']]=meta.parent
    if set(sources)!=selected:
        parser.error(f"missing project metadata: {sorted(selected-set(sources))}")
    with tempfile.TemporaryDirectory(prefix='entry-smoke-') as d:
        scratch=Path(d)
        hooks=scratch/'hooks';hooks.mkdir();(hooks/'sitecustomize.py').write_text(AUDIT_HOOK)
        with ThreadPoolExecutor(max_workers=5) as pool:
            futures=[pool.submit(run,p,root,scratch) for slot,p in sorted(sources.items()) if slot not in WEB]
            items=[f.result() for f in futures]
        for slot in sorted(WEB & selected):
            items.append(run(sources[slot],root,scratch))
    items.sort(key=lambda r:r['slot'])
    report=dict(batch_id=BATCH,checked_at_utc=utc(),python=sys.version.split()[0],
                scope='One registered entry point per isolated project. Python execution events identify project modules; static-server smoke checks verify delivered HTML and browser interactions, and hash the served JS, HTML and CSS. stdout/stderr hashes cover original bytes; summaries express paths relative to the project copy. Independently reviewed research and release status are outside this smoke run.',
                tested=len(items),passed=sum(x['outcome']=='passed' for x in items),
                matched_frozen_source=sum(x['commit_binding']['executed_files_match'] is True for x in items),
                results=items)
    content=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    if args.output:
        args.output.write_text(content,encoding='utf-8')
    else:
        sys.stdout.write(content)
    return int(report['tested']!=report['passed'] or report['tested']!=report['matched_frozen_source'])


if __name__=='__main__':
    raise SystemExit(main())
