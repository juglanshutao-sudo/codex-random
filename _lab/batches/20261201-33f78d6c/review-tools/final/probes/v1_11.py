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
review(4,0,'--label','disposition');learn2=d/'learn2.jsonl';learn2.write_text(c(db,'export','training').stdout);print('signed numeric ticket history',p('show','job-4')['history']);empty_out=d/'broken.sqlite';print('failed retrain',c(empty_out,'train',learn2,code=1).stderr.strip());assert not empty_out.exists()
print('old database intact',p('show','job-4')['revision'],len(p('queue','--all')));print('existing db',c(db,'train',src/'data/train.jsonl',code=1).stderr.strip())
