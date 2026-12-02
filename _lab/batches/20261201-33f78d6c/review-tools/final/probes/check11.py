from common import *
import collections
src,d=setup('11');cli=src/'loom.py';db=d/'desk.sqlite';print('work',d)
def c(store,*args,code=0):return run(cli,store,*args,code=code)
def p(*args):return json.loads(c(db,*args).stdout)
def jsonl(path,rows):
    path.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows));return path
def docs(label,idx,text):
    return dict(id=f'job-{idx}',group=f'case-{idx}',source=f'independent transcribed ticket {idx}',text=text,**({'label':label} if label else {}))
base=p('train',src/'data/train.jsonl')
report=p('evaluate',src/'data/holdout.jsonl')
print('holdout', {k:report[k] for k in ('documents','groups','proposed','correct_proposals','forced_top1_accuracy','majority_accuracy')})
orig=[json.loads(s) for s in (src/'data/train.jsonl').read_text().splitlines()]
hold=[json.loads(s) for s in (src/'data/holdout.jsonl').read_text().splitlines()]
for key in ['id','group','text']:assert set(r[key] for r in orig).isdisjoint(r[key] for r in hold)
samples=[docs('facilities',1,'Please patch the roof leak before the crates arrive.'),docs('digitization',2,'Please rescan the photographs, the edges are cropped.'),docs('disposition',3,'Retention schedule expired; can the signed originals be destroyed?'),docs(None,4,'123-456/2026'),docs(None,5,'Sunday brunch at the pier?')]
ticket=jsonl(d/'own.jsonl',[{k:v for k,v in r.items() if k!='label'} for r in samples]);a=p('route',ticket);assert p('route',ticket)==a;print('fresh',[(r['id'],r['proposal']) for r in a['documents']]);assert len(p('queue'))==5
def review(idx,rev,*steps):return p('review','job-'+str(idx),'--at',rev,*steps,'--actor','LC','--reason','Checked assigned paper case')
review(1,0,'--label','facilities'); review(5,0,'--exclude')
print('stale',c(db,'review','job-1','--at',0,'--exclude','--actor','JO','--reason','old',code=1).stderr.strip())
learn=d/'learn.jsonl';learn.write_text(c(db,'export','training').stdout);nxt=d/'next.sqlite';n=json.loads(c(nxt,'train',learn).stdout);assert n['documents']==110
assert len([r for r in c(db,'export','audit').stdout.splitlines() if r])==5
review(4,0,'--label','disposition');learn2=d/'learn2.jsonl';learn2.write_text(c(db,'export','training').stdout);print('signed numeric ticket history',p('show','job-4')['history'])
new=d/'numeric.sqlite';r=json.loads(c(new,'train',learn2).stdout);assert (r['documents'],r['learned_documents'],r['audit_only_ids'])==(111,110,['job-4']);print('W11-1',r['documents'],r['learned_documents'],r['audit_only_ids'])
ne=[json.loads(l) for l in c(new,'export','training').stdout.splitlines()];a=next(v for v in ne if v['id']=='job-4');assert a['label']=='disposition' and a['text']=='123-456/2026' and a['tag_loom_review']['history']==p('show','job-4')['history'];print('numeric audit recovered in new db')
before=sh(new);diag=json.loads(c(new,'diagnose','--margins',0,1,4,1000).stdout);assert sh(new)==before and diag['audit_only_ids']==['job-4']
print('diagnose after retrain', [(x['min_margin'],x['proposed'],x['wrong_proposals'],x['abstained']) for x in diag['policies']])
small=d/'small.sqlite';cls=[dict(id=str(i),source='ledger',group=g,text=t,label=l) for i,(g,t,l) in enumerate([('A','concert rehearsal venue balcony','music'),('B','musical rehearsal balcony seats','music'),('C','storage pipe shelves','storage'),('Z','99-000','storage')])]
c(small,'train',jsonl(d/'small.jsonl',cls));v=json.loads(c(small,'diagnose','--margins',0,100).stdout);assert v['scored_groups']=={'A':1,'B':1} and v['skipped_groups']==[{'group':'C','documents':1,'missing_labels':['storage']}] and v['audit_only_ids']==['3'];print('custom diagnostic',v['scored_groups'],v['skipped_groups'],v['audit_only_ids'])
oldroot=d.parent/'history';olddb=next(oldroot.glob('p11-*/desk.sqlite'));h=sh(olddb);old=json.loads(c(olddb,'show','job-4').stdout);assert old['training_use']=='audit_only_no_terms' and sh(olddb)==h
legacy_export=next(oldroot.glob('p11-*/learn2.jsonl'));r=json.loads(c(d/'legacy-repaired.sqlite','train',legacy_export).stdout);assert r['audit_only_ids']==['job-4'];print('actual V1 db and exported failing JSONL recovered')
demo=d/'feedback';run(src/'tools/demo.py',demo);probes=[]
for key in ('desk.sqlite','next.sqlite'):
    store=demo/key;c(store,'route',src/'examples/feedback-probe.jsonl');a=json.loads(c(store,'show','probe-copy').stdout);probes.append(a['prediction']['proposal']);print('feedback',key,a['prediction']['proposal'],a['prediction']['margin'])
assert probes==[None,'digitization']
