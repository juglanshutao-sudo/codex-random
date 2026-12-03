'use strict';
const Picot = (() => {
  const name = /^[A-Za-z][A-Za-z0-9_]{0,23}$/;
  const faceName = value => value === 0 ? '正面' : '反面';
  const loc = row => 'L' + row.line + (row.iter ? ' · 第' + row.iter + '遍' : '');
  const fail = (row, msg) => { throw new Error(loc(row) + '　' + msg); };
  function number(s, row) {
    if (!/^-?\d{1,4}(\.\d{1,2})?$/.test(s) || Math.abs(+s) > 2400) fail(row, '坐标应在 −2400 至 2400 之间');
    return +s;
  }
  function compile(source) {
    if (typeof source !== 'string' || source.length > 80000) throw Error('记谱限 80000 字符');
    const raw = source.split(/\r?\n/).map((s,i)=>({s:s.split('#')[0].trim(), line:i+1, iter:0})).filter(r=>r.s);
    let title = '', note = '', finish = '', group = null;
    const rows = [];
    for (const r of raw) {
      if (/^repeat\b/.test(r.s)) {
        const m = r.s.match(/^repeat (\d+) shift (-?[\d.]+) (-?[\d.]+)$/);
        if (group || !m || +m[1]<1 || +m[1]>32) fail(r,'repeat 格式为 repeat 1至32 shift dx dy，不可嵌套');
        group = {n:+m[1], dx:number(m[2],r), dy:number(m[3],r), body:[], start:r}; continue;
      }
      if (r.s === 'end') {
        if (!group || !group.body.length) fail(r,'end 缺少有内容的 repeat');
        if (rows.length + group.n*group.body.length > 600) fail(r,'展开后限 600 步');
        for(let i=1;i<=group.n;i++) for(const b of group.body) rows.push({...b,iter:i,s:b.s.replaceAll('$prev',String(i-1)).replaceAll('$i',String(i)),dx:group.dx*(i-1),dy:group.dy*(i-1)});
        group=null; continue;
      }
      if (group) group.body.push(r); else rows.push(r);
    }
    if (group) fail(group.start,'repeat 缺少 end');
    if (rows.length>600) throw Error('展开后限 600 步');
    const steps=[], units=new Map(), defs=new Map(), events=[], joins=[], errors=[];
    let face=0, ds=0;
    function add(step, kind, value, index) {
      const e={event:events.length+1, step:step.num, face, line:step.line,iter:step.iter,kind,value,index};
      events.push(e); step.events.push(e); return e;
    }
    for (const r of rows) {
      const meta = r.s.match(/^(title|note|finish)\s+(.+)$/);
      if (meta) {
        if (r.iter || meta[2].length > 200) fail(r,'说明每项最多 200 字且须写在重复段外');
        if(meta[1]==='title') { if(title) fail(r,'标题重复'); title=meta[2]; }
        if(meta[1]==='note') { if(note) fail(r,'材料说明重复'); note=meta[2]; }
        if(meta[1]==='finish') { if(finish) fail(r,'收尾说明重复'); finish=meta[2]; }
        continue;
      }
      const step={...r,num:steps.length+1,face,events:[],ds:0};
      steps.push(step);
      if (r.s === 'RW') {step.kind='RW'; add(step,'RW',1-face,0); face=1-face; continue;}
      const halves=r.s.split(':');
      if(halves.length!==2) fail(r,'单元需要一个冒号将坐标与针序隔开');
      const [kind,id,...coords]=halves[0].trim().split(/\s+/);
      if(!['R','C'].includes(kind) || coords.length !== (kind==='R'?5:6)) fail(r,'环需五个几何值，链需六个坐标值');
      if(!name.test(id) || units.has(id)) fail(r,'单元名无效或重复：'+id);
      const xy=coords.map(v=>number(v,r));
      for(let k=0;k<(kind==='R'?4:6);k++) xy[k]+=k%2?(r.dy||0):(r.dx||0);
      if(kind==='R' && (xy[4]<5 || xy[4]>300 || Math.hypot(xy[2]-xy[0],xy[3]-xy[1])<10)) fail(r,'环宽需在 5 至 300，轴长至少 10');
      if(kind==='C' && Math.hypot(xy[4]-xy[0],xy[5]-xy[1])<5) fail(r,'链的两端至少相距 5');
      Object.assign(step,{kind,id,xy,tokens:halves[1].trim().split(/\s+/)}); units.set(id,step);
      if(step.tokens.length>100) fail(r,'每个单元最多 100 个针序记号');
      if(!/^\d+$/.test(step.tokens[0]) || !/^\d+$/.test(step.tokens.at(-1))) fail(r,'开头和末尾须为正数双针');
      add(step,'begin',id,0);
      for(const [i,t] of step.tokens.entries()){
        let e;
        if(/^[1-9]\d{0,2}$/.test(t)) {step.ds+=+t; ds+=+t; e=add(step,'ds',+t,i+1);}
        else if(t[0]==='-' && name.test(t.slice(1))) {
          const key=id+'.'+t.slice(1);
          if(defs.has(key)) fail(r,'重复命名耳圈：'+key);
          e=add(step,'picot',key,i+1); defs.set(key,e);
        } else if(t[0]==='+' && t.slice(1).split('.').length===2 && t.slice(1).split('.').every(x=>name.test(x))) {
          e=add(step,'join',t.slice(1),i+1); joins.push(e);
        } else fail(r,'第 '+(i+1)+' 个记号无效：'+t);
        e.after=step.ds;
      }
      add(step,kind==='R'?'close':'end',id,0);
    }
    if (!units.size) throw Error('至少需要一个环或链');
    const uses=new Map();
    for(const j of joins){
      j.target=defs.get(j.value)||null;
      j.status=!j.target?'missing':j.target.event>=j.event?'future':'ok';
      if(j.status!=='ok') errors.push(j);
      else {j.use=(uses.get(j.value)||0)+1; uses.set(j.value,j.use);}
    }
    return {title:title||'未命名图样',note,finish,steps,units,defs,events,joins,errors,ds,face,uses};
  }
  function witness(j) {
    const a='E'+j.event+' '+loc(j)+' 记号'+j.index+' '+faceName(j.face);
    if(!j.target) return a+' → '+j.value+'：全谱无此耳圈';
    const b='E'+j.target.event+' '+loc(j.target)+' 记号'+j.target.index+' '+faceName(j.target.face);
    return a+' → '+j.value+' · '+b+(j.status==='future'?'（此刻尚未形成）':'（第'+j.use+'次接入）');
  }
  return {compile,witness,faceName,loc};
})();
if(typeof module!=='undefined') module.exports=Picot;
