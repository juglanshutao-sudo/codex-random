"""Fresh final review, resumable phases. Writes only this review directory.

Usage: python -B recheck.py core|matrix|certificates|install
The independent_model module imports no product package. Raw subprocess logs,
timestamps, exit codes, stdout/stderr hashes and independent assertions persist.
"""
from pathlib import Path
from collections import Counter
import base64, copy, datetime, hashlib, itertools, json, os, platform, shutil, subprocess, sys, time
import xml.etree.ElementTree as ET
import independent_model as ref

HERE=Path(__file__).resolve().parent;PROJECT=HERE.parents[2]
CODE,RUN,INPUTS=HERE/'code',HERE/'run',HERE/'inputs'
ENV=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(HERE/'tmp'))

def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')
def read(path):return json.loads(path.read_text())
def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def rows(path):return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
def append(path,value):
    with path.open('a') as f:f.write(json.dumps(value,sort_keys=True)+'\n')
def require(label,condition,detail=None):
    append(HERE/'assertions.jsonl',{'at_utc':stamp(),'label':label,'passed':bool(condition),'detail':detail})
    assert condition,(label,detail)
def command(label,argv,expected=0,cwd=CODE,env=ENV):
    started=stamp();t=time.monotonic()
    p=subprocess.run(list(map(str,argv)),cwd=cwd,env=env,text=True,capture_output=True)
    row={'label':label,'argv':list(map(str,argv)),'cwd':str(cwd),'started_utc':started,'finished_utc':stamp(),
         'elapsed_seconds':round(time.monotonic()-t,6),'exit_code':p.returncode,'expected_exit_code':expected,
         'stdout_sha256':ref.sha(p.stdout.encode()),'stderr_sha256':ref.sha(p.stderr.encode()),'stdout':p.stdout,'stderr':p.stderr}
    append(HERE/'commands.jsonl',row);print(label,p.returncode,flush=True)
    assert p.returncode==expected,row
    try:return json.loads(p.stdout or p.stderr)
    except ValueError:return p.stdout
def cli(label,*args,expected=0):return command(label,[sys.executable,'-B','-m','window_courier',*args,'--json'],expected)
def simulate(label,source,flags=(),faults=None,expected=0):
    out=RUN/label;args=['simulate',source,'--output',out,*map(str,flags)]
    if faults:args+=['--faults',faults]
    result=cli(label,*args,expected=expected);return out,result
def script(name,rules):
    path=INPUTS/(name+'.json');write_json(path,{'schema':'window-courier-faults-v1','rules':rules});return path
def model_compare(label,folder,source,script_doc=None,spec=None,selection=None):
    manifest=read(folder/'manifest.json')
    expected=ref.simulate(source,manifest['config'],script_doc,spec,selection)
    actual=ref.check_bundle(folder,source,expected)
    require(label+'-independent-wire-bytes-and-time',True,{**actual,'model_outcome':expected['outcome']})
    return expected,actual
def flags(identity='seq-only',window=2,timeout=50,max_time=500,seq_bits=2,epoch_bits=8,chunk=1):
    return ['--identity',identity,'--seq-bits',seq_bits,'--epoch-bits',epoch_bits,'--window',window,
            '--chunk-size',chunk,'--timeout',timeout,'--delay-min',1,'--delay-max',1,'--max-time',max_time]
def setup():
    for path in (RUN,INPUTS,HERE/'tmp'):path.mkdir(exist_ok=True)
    copied=[]
    for item in read(HERE/'source-binding.json')['files']:
        name=item['path']
        if name.startswith(('window_courier/','tests/','scripts/','examples/','experiments/')) or name in {'README.md','LICENSE','pyproject.toml'}:
            data=(PROJECT/name).read_bytes();assert ref.sha(data)==item['sha256'],name
            dest=CODE/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);copied.append(item)
    write_json(HERE/'copied-files.json',copied)

def core():
    setup()
    command('version',[sys.executable,'-B','-m','window_courier','--version'])
    command('help',[sys.executable,'-B','-m','window_courier','--help'])
    command('existing-tests',[sys.executable,'-B','-m','unittest','discover','-s','tests','-v'])
    source=INPUTS/'independent93.bin';source.write_bytes(bytes((i*i+17*i)%256 for i in range(93)))
    common=['--seq-bits',2,'--epoch-bits',8,'--window',2,'--chunk-size',3,'--seed',9231224,
            '--data-loss',.2,'--ack-loss',.2,'--duplicate',.3,'--corrupt',.1,'--delay-max',7,'--timeout',9]
    folder,result=simulate('main-transfer',source,common)
    result_check=ref.check_bundle(folder,source.read_bytes())
    require('main-exact-original-bytes',result_check['bytes_equal'] and result['stats']['sequence_wraps']>=8,result_check)
    cli('main-external-verify','verify',folder,'--source',source)
    replay=RUN/'main-replay';cli('main-replay','replay',folder,'--output',replay)
    require('main-four-artifacts-replay-identical',all((folder/f).read_bytes()==(replay/f).read_bytes() for f in ('input.bin','recovered.bin','events.jsonl','decisions.json')))
    repeated,_=simulate('main-repeat',source,common)
    require('deterministic-seed-four-artifacts',all((folder/f).read_bytes()==(repeated/f).read_bytes() for f in ('input.bin','recovered.bin','events.jsonl','decisions.json')))
    cli('main-inspect','inspect',folder,'--event','timeout','--limit',6)
    cli('main-render','render',folder,'--output',RUN/'main.svg','--limit',12)
    require('main-valid-SVG',ET.parse(RUN/'main.svg').getroot().tag.endswith('svg'))
    before=ref.sha((folder/'manifest.json').read_bytes());simulate('main-transfer',source,common,expected=2)
    require('existing-output-unchanged',ref.sha((folder/'manifest.json').read_bytes())==before)
    invalid,_=simulate('bad-window',source,['--seq-bits',2,'--window',3],expected=2);require('bad-window-no-output',not invalid.exists())
    bad=script('bad-flip',[{'match':{'tx':2},'copies':[{'delay':1,'flip_byte':999}]}])
    invalid,_=simulate('bad-midrun-flip',source,flags(identity='epoch'),bad,expected=2);require('invalid-midrun-no-output',not invalid.exists())
    tiny=INPUTS/'tiny3.bin';tiny.write_bytes(b'abc');over=INPUTS/'over4.bin';over.write_bytes(b'abcd')
    folder,_=simulate('capacity-exact',tiny,flags(identity='epoch',seq_bits=1,epoch_bits=1,window=1))
    model_compare('capacity-exact',folder,tiny.read_bytes())
    invalid,_=simulate('capacity-overflow',over,flags(identity='epoch',seq_bits=1,epoch_bits=1,window=1),expected=2)
    require('finite-epoch-overflow-before-output',not invalid.exists())
    losses=script('last-ack-fin-loss',[{'match':{'kind':'ACK','epoch':0,'seq':2,'nth':1},'copies':[]},
        {'match':{'kind':'FIN','epoch':0,'seq':3,'nth':1},'copies':[]},{'match':{'kind':'ACK','epoch':0,'seq':3,'nth':1},'copies':[]}])
    folder,result=simulate('last-ack-fin-loss',tiny,flags(identity='epoch',seq_bits=3,timeout=7),losses)
    model_compare('last-ack-fin-loss',folder,tiny.read_bytes(),read(losses));require('FIN-retransmitted-after-final-ACK-loss',result['stats']['fin_transmissions']>=3)
    one=INPUTS/'one.bin';one.write_bytes(b'Q')
    ttl=script('ttl-equality',[{'match':{'kind':'DATA','nth':1},'copies':[{'delay':5},{'delay':6}]}])
    folder,_=simulate('ttl-equality',one,[*flags(identity='epoch',timeout=20),'--lifetime',5],ttl)
    model_compare('ttl-equality',folder,one.read_bytes(),read(ttl))
    events=[json.loads(x) for x in (folder/'events.jsonl').read_text().splitlines()]
    arrival=next(x for x in events if x['event']=='arrival' and x['tx']==1)
    expire=next(x for x in events if x['event']=='packet_expire' and x['tx']==1)
    require('TTL-L-arrives-Lplus1-expires',arrival['at']==expire['at']==5 and arrival['id']<expire['id'])
    expire_all=script('ttl-all-expire',[{'match':{'kind':'DATA'},'copies':[{'delay':6}]}])
    folder,_=simulate('ttl-incomplete',one,[*flags(identity='epoch',timeout=7,max_time=25),'--lifetime',5],expire_all,3)
    model_compare('ttl-incomplete',folder,one.read_bytes(),read(expire_all))
    cli('incomplete-not-exportable','witness-export',folder,'--output',RUN/'incomplete-witness.json',expected=2)
    empty=INPUTS/'empty.bin';empty.write_bytes(b'');folder,_=simulate('empty-FIN-only',empty,flags(identity='epoch'))
    model_compare('empty-FIN-only',folder,b'')
    cli('passing-not-exportable','witness-export',folder,'--output',RUN/'passing-witness.json',expected=2)

    alias=INPUTS/'alias12.bin';alias.write_bytes(bytes(range(12)))
    custom=INPUTS/'independent12.bin';custom.write_bytes(bytes((17+37*i)%256 for i in range(12)))
    custom_fault=script('two-distinct-wrong-bytes',[
        {'match':{'tx':1},'copies':[{'delay':1},{'delay':5}],'label':'first-wrong-byte'},
        {'match':{'tx':2},'copies':[{'delay':1},{'delay':5}],'label':'second-wrong-byte'},
        {'match':{'tx':4},'copies':[{'delay':1},{'delay':101}],'label':'expired-noise-A'},
        {'match':{'tx':6},'copies':[{'delay':1},{'delay':101}],'label':'expired-noise-B'}])
    cases={}
    for name,src,faults,timeout,max_time in (
        ('data6',alias,CODE/'examples/reducer-data-noisy.json',50,500),
        ('ack6',alias,CODE/'examples/reducer-ack-noisy.json',30,500),
        ('bounded-ack2',alias,CODE/'examples/ack-alias.json',30,50),
        ('independent-two-errors4',custom,custom_fault,50,500)):
        folder,_=simulate(name,src,flags(timeout=timeout,max_time=max_time),faults,3)
        expected,actual=model_compare(name,folder,src.read_bytes(),read(faults))
        require(name+'-completed-failure',expected['outcome']=='target_failure' and actual['signature'] is not None)
        witness=RUN/(name+'.witness.json');exported=cli(name+'-export','witness-export',folder,'--output',witness)
        spec=read(witness);require(name+'-target-independent',spec['target']==expected['signature'])
        cases[name]={'source':str(src),'bundle':str(folder),'witness':str(witness),'initial_selected':spec['selected']}
        if name in ('data6','ack6'):
            require(name+'-six-interventions',len(spec['selected'])==6)
            protected,_=simulate(name+'-epoch-control',src,flags(identity='epoch',timeout=timeout),faults)
            model_compare(name+'-epoch-control',protected,src.read_bytes(),read(faults))
            require(name+'-epoch-exact', (protected/'recovered.bin').read_bytes()==src.read_bytes())
            cli(name+'-strict-failing-replay','replay',folder,'--output',RUN/(name+'-replay'),expected=3)
    require('original-DATA-exact-wrong-bytes',(RUN/'data6/recovered.bin').read_bytes()==bytes([0,1,2,3,0,5,6,7,8,9,10,11]))
    require('original-ACK-exact-buffered-bytes',(RUN/'ack6/recovered.bin').read_bytes()==bytes([0,1,2,3,8,5,10,11]))
    write_json(HERE/'cases.json',cases)

    # An exportable failure with a harmless prefix duplicate shifts later tx.
    retarget=script('retarget-prefix',[
        {'match':{'tx':1},'copies':[{'delay':1},{'delay':9}],'label':'old-zero'},
        {'match':{'tx':3},'copies':[{'delay':1},{'delay':2}],'label':'prefix-duplicate'},
        {'match':{'tx':8},'copies':[{'delay':1},{'delay':101}],'label':'late-DATA-choice'}])
    folder,_=simulate('retarget-original',custom,flags(window=1,timeout=30),retarget,3)
    model_compare('retarget-original',folder,custom.read_bytes(),read(retarget))
    witness=RUN/'retarget.witness.json';cli('retarget-export','witness-export',folder,'--output',witness)
    spec=read(witness);edited=RUN/'retarget.edited.json'
    cli('retarget-edit-save','witness-edit',witness,'--disable','d000003','--output',edited)
    out=RUN/'retarget-edited-run';record=cli('retarget-reopen-run','witness-run',edited,'--output',out)
    expected,actual=model_compare('retarget-edited',out,custom.read_bytes(),spec=read(edited))
    intended=spec['baseline']['decisions'][7]
    match=next(x for x in record['matches'] if x['id']=='d000008');decision=read(out/'decisions.json')['decisions'][match['tx']-1]
    require('wire-guard-follows-same-DATA-to-new-tx',match['tx']!=8 and decision['wire_hex']==intended['wire_hex'] and decision['kind']=='DATA',{'origin_tx':8,'actual_tx':match['tx'],'wire_hex':decision['wire_hex']})
    naive=read(retarget);naive['rules']=[x for x in naive['rules'] if x['match']['tx']!=3];path=INPUTS/'naive-retained-tx.json';write_json(path,naive)
    naive_out,_=simulate('retarget-naive',custom,flags(window=1,timeout=30),path,3)
    model_compare('retarget-naive',naive_out,custom.read_bytes(),naive)
    wrong=read(naive_out/'decisions.json')['decisions'][7]
    require('same-tx-is-not-same-packet',wrong['wire_hex']!=intended['wire_hex'] and wrong['kind']=='ACK',{'original':intended,'naive_tx8':wrong})
    write_json(HERE/'retarget-proof.json',{'intended':intended,'guarded_match':match,'guarded_decision':decision,'naive_tx8':wrong})

def matrix():
    cases=read(HERE/'cases.json');summaries={}
    for name,case in cases.items():
        spec=read(Path(case['witness']));source=base64.b64decode(spec['input_b64']);config=spec['baseline']['manifest']['config']
        ids=spec['selected'];outcomes=Counter();targets=[];unknown=[]
        log=HERE/(name+'-subsets.jsonl');assert not log.exists()
        for mask in range(1<<len(ids)):
            selected=[oid for i,oid in enumerate(ids) if mask&(1<<i)]
            expected=ref.simulate(source,config,spec=spec,selected=selected)
            candidate=copy.deepcopy(spec);candidate['selected']=selected
            path=INPUTS/'subsets'/(name+'-'+str(mask)+'.json');write_json(path,candidate)
            out=RUN/'subset-current'
            actual=cli('subset-'+name+'-'+str(mask),'witness-run',path,'--output',out,
                       expected={'target_failure':0,'unknown':5,'pass':3,'different_failure':3}[expected['outcome']])
            bundle=ref.check_bundle(out,source,expected)
            assert actual['observation']['outcome']==expected['outcome']
            assert actual['observation']['signature']==expected['signature']
            assert actual['matches']==expected['matches'] and actual['unmatched']==expected['unmatched']
            wire=read(out/'decisions.json')['decisions']
            append(log,{'mask':mask,'selected':selected,'input_path':str(path.relative_to(HERE)),
                'expected_outcome':expected['outcome'],'actual_outcome':actual['observation']['outcome'],
                'expected_recovered_hex':expected['recovered'].hex(),'expected_stats':expected['stats'],
                'expected_wire_sha256':ref.sha(ref.canonical(expected['decisions']).encode()),
                'actual_decisions':wire,'actual_bundle_check':bundle,'actual_observation':actual['observation'],
                'matches':actual['matches'],'unmatched':actual['unmatched']})
            outcomes[expected['outcome']]+=1
            if expected['outcome']=='target_failure':targets.append(selected)
            if expected['outcome']=='unknown':unknown.append(selected)
            shutil.rmtree(out)
        summaries[name]={'subsets':1<<len(ids),'outcomes':dict(outcomes),'known_target_minimum_size':min(map(len,targets)) if targets else None,
                         'global_minimum_in_this_enumeration':None if unknown else min(map(len,targets)) if targets else None,'unknown_subsets':unknown}
        require(name+'-all-subsets-independent',True,summaries[name])
    bounded=rows(HERE/'bounded-ack2-subsets.jsonl')
    unresolved=next(row for row in bounded if row['expected_outcome']=='unknown')
    require('equal-bytes-with-undrained-timers-is-unknown',unresolved['actual_bundle_check']['bytes_equal'] and unresolved['expected_stats']['termination']=='time_limit',unresolved['selected'])
    custom=rows(HERE/'independent-two-errors4-subsets.jsonl');target=read(Path(cases['independent-two-errors4']['witness']))['target']
    different=[row for row in custom if row['actual_outcome']=='different_failure' and row['actual_observation']['signature']['failure_class']==target['failure_class'] and
               row['actual_observation']['signature']['first_mismatch']==target['first_mismatch'] and row['actual_observation']['signature']['actual_byte']==target['actual_byte']]
    require('same-class-and-first-byte-not-same-target',bool(different),[r['selected'] for r in different])
    write_json(HERE/'subset-summary.json',summaries)

def certificates():
    cases=read(HERE/'cases.json');results={}
    original=Path(cases['data6']['witness']);spec=read(original);edited=RUN/'edited-five.json'
    cli('edit-five-save','witness-edit',original,'--disable','d000002','--output',edited)
    require('editing-only-selection',read(edited)['binding_sha256']==spec['binding_sha256'] and len(read(edited)['selected'])==5)
    reopened=RUN/'edited-five-run';cli('edited-new-process-run','witness-run',edited,'--output',reopened)
    model_compare('edited-five',reopened,base64.b64decode(spec['input_b64']),spec=read(edited))
    cli('edited-strict-replay','replay',reopened,'--output',RUN/'edited-five-replay',expected=3)
    for name,case in [*cases.items(),('edited-five',{'witness':str(edited)})]:
        path=Path(case['witness']);out=RUN/(name+'-reduced');expected=5 if name=='bounded-ack2' else 0
        result=cli('reduce-'+name,'reduce',path,'--output',out,'--max-runs',100,expected=expected)
        verified=cli('verify-'+name,'verify-reduction',out,'--witness',path,'--max-runs',100,expected=expected)
        cert=read(out/'certificate.json');results[name]={'directory':str(out),'certificate':cert,'verification':verified}
        require(name+'-no-global-claim',cert['global_minimum_claimed'] is False and verified['global_minimum_claimed'] is False)
        w=read(path);source=base64.b64decode(w['input_b64']);reference=ref.simulate(source,w['baseline']['manifest']['config'],spec=w,selected=cert['best_selected'])
        actual=ref.check_bundle(out/'best',source,reference)
        require(name+'-same-exact-target',reference['outcome']=='target_failure' and actual['signature']==w['target'])
        for neighbor in cert['neighbors']:
            answer=ref.simulate(source,w['baseline']['manifest']['config'],spec=w,selected=neighbor['selected'])
            require(name+'-neighbor-'+neighbor['removed'],answer['outcome']==neighbor['outcome'])
        if name in ('data6','ack6'):
            require(name+'-expected-reduction-count',len(cert['initial_selected'])==6 and len(cert['best_selected'])==(1 if name=='data6' else 2))
        if name=='bounded-ack2':require('unknown-neighbor-cannot-sign-minimality',cert['status']=='unknown' and verified['integrity_verified'] and not verified['one_minimal_verified'])
    full=results['data6']['certificate'];full_dir=Path(results['data6']['directory'])
    for budget in (0,1,2):
        out=RUN/('budget-'+str(budget));value=cli('budget-'+str(budget),'reduce',original,'--output',out,'--max-runs',budget,expected=5)
        require('budget-'+str(budget)+'-exact-accounting',value['runs_used']==budget and value['status']=='unknown')
        checked=cli('audit-budget-'+str(budget),'verify-reduction',out,'--witness',original,expected=5)
        require('budget-'+str(budget)+'-not-minimal',not checked['one_minimal_verified'])
    exact=cli('exact-sufficient-budget','reduce',original,'--output',RUN/'exact-budget','--max-runs',full['runs_used'])
    require('exact-budget-completes',exact['status']=='one_minimal' and exact['best_selected']==full['best_selected'])
    insufficient=cli('verifier-own-budget','verify-reduction',full_dir,'--max-runs',full['runs_used']-1,expected=5)
    require('verification-budget-is-unknown',not insufficient['integrity_verified'] and not insufficient['one_minimal_verified'])
    clean=copy.deepcopy(spec);clean['selected']=[];clean_path=INPUTS/'clean-selection.json';write_json(clean_path,clean)
    cli('clean-run-not-target','witness-run',clean_path,'--output',RUN/'clean-run',expected=3)
    cli('clean-run-valid-bytes','verify',RUN/'clean-run','--source',Path(cases['data6']['source']))
    result=cli('clean-reduction-not-target','reduce',clean_path,'--output',RUN/'clean-reduction',expected=3)
    require('not-target-no-best',result['status']=='not_target' and not(RUN/'clean-reduction/best').exists())
    cli('clean-reduction-audit','verify-reduction',RUN/'clean-reduction',expected=3)

    def bind(value):return ref.sha(ref.canonical({k:v for k,v in value.items() if k not in ('selected','binding_sha256')}).encode())
    for kind in ('input','config','target','exact-target-rebound','valid-CRC-wire-rebound'):
        forged=copy.deepcopy(spec)
        if kind=='input':forged['input_b64']=base64.b64encode(b'different source').decode()
        elif kind=='config':forged['baseline']['manifest']['config']['timeout']+=1
        elif kind=='target':forged['target']['failure_class']='length_shortfall'
        elif kind=='exact-target-rebound':
            forged['target']['recovered_sha256']='0'*64;forged['binding_sha256']=bind(forged)
        else:
            raw=bytes.fromhex(forged['baseline']['decisions'][0]['wire_hex']);k,e,s,payload=ref.decode(raw,forged['baseline']['manifest']['config'])
            forged['baseline']['decisions'][0]['wire_hex']=ref.encode(k,e,s,bytes([payload[0]^1])+payload[1:]).hex();forged['binding_sha256']=bind(forged)
        path=INPUTS/('forged-'+kind+'.json');write_json(path,forged);out=RUN/('rejected-'+kind)
        cli('reject-'+kind,'witness-run',path,'--output',out,expected=4 if kind.endswith('rebound') else 2)
        require(kind+'-no-output',not out.exists())
    for kind in ('missing-neighbor','false-wire-fingerprint','false-global-claim','unknown-to-minimal','coherent-best-file-edit'):
        origin=Path(results['bounded-ack2']['directory']) if kind=='unknown-to-minimal' else full_dir
        dest=RUN/('tampered-'+kind);shutil.copytree(origin,dest);cert=read(dest/'certificate.json')
        if kind=='missing-neighbor':cert['neighbors']=[]
        elif kind=='false-wire-fingerprint':cert['evaluations'][1]['fingerprint']['files']['decisions.json']='0'*64
        elif kind=='false-global-claim':cert['global_minimum_claimed']=True
        elif kind=='unknown-to-minimal':cert['status']='one_minimal';cert['reason']=None
        else:
            output=dest/'best/recovered.bin';raw=bytearray(output.read_bytes());raw[-1]^=1;output.write_bytes(raw)
            manifest=read(dest/'best/manifest.json');manifest['files']['recovered.bin']=ref.sha(raw);write_json(dest/'best/manifest.json',manifest)
            cert['evaluations'][cert['best_run']-1]['fingerprint']['files']['recovered.bin']=ref.sha(raw)
        write_json(dest/'certificate.json',cert)
        cli('reject-certificate-'+kind,'verify-reduction',dest,expected=4)
    cli('external-selection-anchor','verify-reduction',full_dir,'--witness',edited,expected=4)
    reformatted=RUN/'reformatted-certificate';shutil.copytree(full_dir,reformatted)
    raw=(json.dumps(read(reformatted/'witness.json'),separators=(',',':'))+'\n').encode();(reformatted/'witness.json').write_bytes(raw)
    cert=read(reformatted/'certificate.json');cert['witness_sha256']=ref.sha(raw);write_json(reformatted/'certificate.json',cert)
    cli('recomputed-whitespace-hash-reexecutes','verify-reduction',reformatted,'--witness',original)
    for kind in ('wire','extra-decision'):
        dest=RUN/('tampered-replay-'+kind);shutil.copytree(Path(cases['data6']['bundle']),dest)
        trace=read(dest/'decisions.json')
        if kind=='wire':
            d=trace['decisions'][0];k,e,s,payload=ref.decode(bytes.fromhex(d['wire_hex']),spec['baseline']['manifest']['config']);d['wire_hex']=ref.encode(k,e,s,bytes([payload[0]^1])).hex()
        else:trace['decisions'].append(copy.deepcopy(trace['decisions'][-1]))
        write_json(dest/'decisions.json',trace);manifest=read(dest/'manifest.json');manifest['files']['decisions.json']=ref.sha((dest/'decisions.json').read_bytes());write_json(dest/'manifest.json',manifest)
        out=RUN/('rejected-replay-'+kind);cli('strict-replay-reject-'+kind,'replay',dest,'--output',out,expected=4);require('strict-replay-'+kind+'-no-output',not out.exists())
    before=original.read_bytes();cli('edit-refuses-existing-file','witness-edit',original,'--disable','d000002','--output',original,expected=2);require('existing-witness-unchanged',original.read_bytes()==before)
    before=(full_dir/'certificate.json').read_bytes();cli('reduce-refuses-existing-dir','reduce',original,'--output',full_dir,expected=2);require('existing-certificate-unchanged',(full_dir/'certificate.json').read_bytes()==before)
    cli('best-inspect','inspect',full_dir/'best','--event','deliver','--limit',12)
    cli('best-SVG','render',full_dir/'best','--output',RUN/'reduced.svg')
    require('reduced-SVG-valid',ET.parse(RUN/'reduced.svg').getroot().tag.endswith('svg'))
    command('actual-reduction-PNG',[sys.executable,'-B','scripts/render_reduction.py',full_dir,RUN/'reduction-preview.png'])
    write_json(HERE/'reduction-results.json',results)

def install():
    target=HERE/'installed';case=read(HERE/'cases.json')['data6'];source=Path(case['source']);original=Path(case['witness'])
    command('offline-install',[sys.executable,'-m','pip','install','--no-build-isolation','--no-deps','--no-cache-dir','--target',target,CODE])
    env=dict(ENV,PYTHONPATH=str(target));binary=target/'bin/window-courier'
    location=command('installed-import',[sys.executable,'-B','-c','import window_courier;print(window_courier.__file__)'],cwd=RUN,env=env)
    require('installed-provenance',location.strip().startswith(str(target)))
    command('installed-simulate',[binary,'simulate',source,'--output',RUN/'installed-transfer',*map(str,flags(identity='epoch')),'--json'],cwd=RUN,env=env)
    require('installed-exact-bytes',ref.check_bundle(RUN/'installed-transfer',source.read_bytes())['bytes_equal'])
    edited=RUN/'installed-edited.json'
    command('installed-edit',[binary,'witness-edit',original,'--disable','d000002','--output',edited,'--json'],cwd=RUN,env=env)
    command('installed-reopen',[binary,'witness-run',edited,'--output',RUN/'installed-run','--json'],cwd=RUN,env=env)
    command('installed-strict-replay',[binary,'replay',RUN/'installed-run','--output',RUN/'installed-replay','--json'],expected=3,cwd=RUN,env=env)
    command('installed-reduce',[binary,'reduce',edited,'--output',RUN/'installed-reduction','--json'],cwd=RUN,env=env)
    result=command('installed-verify',[binary,'verify-reduction',RUN/'installed-reduction','--witness',edited,'--json'],cwd=RUN,env=env)
    require('installed-minimality-reexecuted',result['one_minimal_verified'])
    shutil.rmtree(target);shutil.rmtree(CODE)

if __name__=='__main__':
    phase=sys.argv[1];assert phase in ('core','matrix','certificates','install')
    globals()[phase]()
    append(HERE/'phases.jsonl',{'phase':phase,'completed_utc':stamp(),'passed':True})
    commands=rows(HERE/'commands.jsonl');checks=rows(HERE/'assertions.jsonl')
    write_json(HERE/'summary.json',{'phases':rows(HERE/'phases.jsonl'),'commands':len(commands),'assertions':len(checks),'all_passed':all(r['passed'] for r in checks),
        'python':sys.version,'platform':platform.platform(),'new_execution_only':True})
    print('PHASE COMPLETE',phase,len(commands),'commands',len(checks),'assertions',flush=True)
