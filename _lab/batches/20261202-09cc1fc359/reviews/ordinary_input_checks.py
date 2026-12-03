from pathlib import Path
import subprocess as sp,tempfile,json
root=Path(__file__).resolve().parents[4]
for n in [7,8,9]:
 dr=root/'_lab/batches/20261202-09cc1fc359/reviews'/f'P{n:02}'
 p=next(root.glob(f'*--09cc1f--p{n:02}'))
 def run(args):
  return sp.run(['python','-B',*map(str,args)],cwd=p,capture_output=True,text=True)
 with tempfile.TemporaryDirectory() as d:
  t=Path(d)
  if n==7:
   obj=json.loads((p/'native/menu-export.json').read_text());rs=json.loads((p/'sample-rules.json').read_text())
   s=obj['sources'];s[4]['settings']['file']=s[0]['settings']['file'];s[0],s[4]=s[4],s[0]
   a0,a4=s[0]['uuid'],s[4]['uuid']
   rs['bindings'][1]['old']=rs['bindings'][0]['old']
   for r in rs['bindings']+rs['mappings']:r['new']=str(p/r['new'])
   f=t/'s.json';c=t/'c.json';o=t/'o.json';f.write_text(json.dumps(obj));c.write_text(json.dumps(rs))
   rr=run(['rehome.py',f,'--config',c,'--root','samples/media','--output',o]);res=f'同旧路径的两个源调换顺序后，同一指针绑定返回 {rr.returncode}。'
   if o.exists(): 
    new=json.loads(o.read_text())['sources'];res+=f" 原为片尾的 UUID {a0} 被写入 {Path(new[0]['settings']['file']).parent.name}，原为片头的 UUID {a4} 被写入 {Path(new[4]['settings']['file']).parent.name}。"
  if n==8:
   c=json.loads((p/'examples/profile.json').read_text());c['reference_offsets_deg']={'D33':7};(t/'p.json').write_text(json.dumps(c));rr=run(['turntable.py','examples/mm.csv',t/'p.json','--out',t/'kit']);res=f"键入不存在的位号 D33，返回 {rr.returncode}，终端显示 {rr.stdout.strip()}；仅 trace.json 记录未命中。"
  if n==9:
   f=t/'r.json';a=run(['strata.py','solve','examples/lesson.tsv','--save',f]);s=f.read_text();j=json.loads(s);s=s.replace('{','{"format":"invalid-duplicate",',1);f.write_text(s);rr=run(['strata.py','replay',f]);res=f'给已归档的见证增加第二个互相矛盾的 format 字段，标准重放命令返回 {rr.returncode}；其他 JSON 消费端可采用首键优先，接收同一字节得到不同含义。'
  print(n,res)
