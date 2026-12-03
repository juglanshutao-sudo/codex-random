export const width=100, height=64;
export const point=(x,y)=>({x,y});
export const clone=x=>JSON.parse(JSON.stringify(x));
export const uid=()=>globalThis.crypto?.randomUUID?.() ?? Math.random().toString(36).slice(2);
export const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
const base={a:point(40,30),b:point(60,29),c:point(49,57),lens:32,aim:'both',seconds:3,reset:false};
export function sample(){
  return {format:'axis-cutboard/1',title:'末班车之前',shots:[
    {...clone(base),id:uid(),title:'站台上的两人',note:'列车进站前，阿青在长椅旁停下。'},
    {...clone(base),id:uid(),title:'阿青的迟疑',note:'她转向朋友，想开口又停住。',c:point(53,52),aim:'a',lens:50,seconds:2},
    {...clone(base),id:uid(),title:'回答之前',note:'从站台另一侧切入，比较视线方向。',c:point(46,7),aim:'b',lens:44,seconds:3}
  ]};
}
export function validate(x){
  const bad=()=>{throw Error('工程格式或镜头参数无效。当前工程已保留。')};
  const string=(v,n)=>typeof v==='string'&&v.length<=n;
  if(x?.format!=='axis-cutboard/1'||!string(x.title,80)||!Array.isArray(x.shots)||!x.shots.length||x.shots.length>120)bad();
  const ids=new Set();
  for(const s of x.shots){
    if(!s||!string(s.id,100)||!s.id||ids.has(s.id)||!string(s.title,80)||!string(s.note,600)||typeof s.reset!=='boolean'||!['both','a','b'].includes(s.aim))bad();
    ids.add(s.id);
    for(const key of ['a','b','c']){
      const p=s[key];
      if(!Number.isFinite(p?.x)||!Number.isFinite(p?.y)||p.x<0||p.x>width||p.y<0||p.y>height)bad();
    }
    if(!Number.isInteger(s.seconds)||s.seconds<1||s.seconds>60||!Number.isInteger(s.lens)||s.lens<18||s.lens>85)bad();
  }
  return x;
}
export function signed(a,b,c){
  const norm=distance(a,b);
  return norm<0.35?null:((b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x))/norm;
}
export function view(s){
  const t=s.aim==='both'?point((s.a.x+s.b.x)/2,(s.a.y+s.b.y)/2):s[s.aim];
  const len=distance(t,s.c), fx=len?(t.x-s.c.x)/len:0,fy=len?(t.y-s.c.y)/len:0;
  const focal=640*s.lens/36;
  function project(p,z=0){
    const u=p.x-s.c.x,v=p.y-s.c.y,depth=u*fx+v*fy;
    if(len<0.3||depth<0.6)return null;
    return {x:320+(-u*fy+v*fx)*focal/depth,y:132+(14-z)*focal/depth,scale:focal/depth,depth};
  }
  const raw=signed(s.a,s.b,s.c),side=raw===null?null:Math.abs(raw)<=1.2?0:Math.sign(raw);
  return {project,raw,side,fx,fy,target:t,aimValid:len>=0.3,a:project(s.a,16),b:project(s.b,16)};
}
export function order(v){
  if(!v.a||!v.b)return '人物投影不全';
  if(Math.abs(v.a.x-v.b.x)<6)return 'A、B 左右重叠';
  return v.a.x<v.b.x?'A 左 · B 右':'B 左 · A 右';
}
// Screen evidence uses the same head reference point as the silhouette projection.
export function projectionText(v){
  const keys=['a','b'];
  const missing=keys.filter(k=>!v[k]);
  const outside=keys.filter(k=>v[k]&&(v[k].x<0||v[k].x>640||v[k].y<0||v[k].y>360));
  const labels=keys=>keys.join('、').toUpperCase();
  const notes=[order(v)];
  if(outside.length)notes.push(labels(outside)+' 头部中心在画外');
  if(missing.length)notes.push(labels(missing)+' 缺少前向投影');
  return notes.join(' · ');
}
export function cut(prev,s){
  const v=view(s),old=prev?view(prev):null;
  let code='same',title='同侧衔接',detail='两机位相对于有向演员轴处在同一侧。';
  if(!v.aimValid){code='invalid';title='取景方向未定';detail='摄影机与瞄点重合，请移动机位或更换瞄点。';}
  else if(v.side===null){code='invalid';title='演员轴未定';detail='两人站位重合或过近，移动一人后再判断。';}
  else if(v.side===0){code='neutral';title='轴上机位';detail='机位距离 A→B 轴不超过 0.12 米。';}
  else if(!prev){code='start';title='起始镜头';detail='从这一镜建立人物的空间关系。';}
  else if(!old.aimValid||old.side===null){code='unknown';title='前镜方向未定';detail='前镜缺少可用空间参照。';}
  else if(old.side===0){code='rebuild';title='轴上后重建';detail='前镜为中性机位，本镜重新给出侧别。';}
  else if(old.side!==v.side){
    const fixed=distance(prev.c,s.c)<0.1,shifted=distance(prev.a,s.a)+distance(prev.b,s.b)>0.2;
    code='cross';title=fixed?'走位换向':shifted?'走位与机位换侧':'机位过轴';
    detail=fixed?'机位保持原位，演员走位改变了有向轴。':shifted?'演员和摄像机都移动了，两镜相对侧别相反。':'演员位置保持，摄像机从动作轴一侧切到另一侧。';
  }
  const geometry=title;
  if(s.reset&&prev&&v.aimValid&&v.side!==null&&v.side!==0){
    code='reset';title='有意重新建立';detail='作者标记此镜重新交代空间。几何记录为「'+geometry+'」。';
  }
  return {code,title,detail,geometry,old,v};
}
export const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const sideText=v=>v.side===null?'轴未定':v.side===0?'轴上':v.side>0?'＋侧':'－侧';

// Relative gaze at an actor, measured against the ray from that actor to the lens.
export function gaze(s,v,key){
  const other=key==='a'?'b':'a',p=s[key],q=s[other],projected=v[key];
  const span=distance(p,q),toCamera=distance(p,s.c);
  if(span<0.35||toCamera<0.3||!projected)return {pose:'unknown',label:'方向未定'};
  const dx=q.x-p.x,dy=q.y-p.y,dot=(dx*(s.c.x-p.x)+dy*(s.c.y-p.y))/(span*toCamera);
  if(dot>Math.cos(Math.PI/12))return {pose:'front',label:'朝向镜头'};
  if(dot<-Math.cos(Math.PI/12))return {pose:'back',label:'背向镜头'};
  const lateral=(p.x-s.c.x)*-v.fy+(p.y-s.c.y)*v.fx;
  const slope=(-dx*v.fy+dy*v.fx)*projected.depth-lateral*(dx*v.fx+dy*v.fy);
  return slope<0?{pose:'left',label:'看向画左'}:{pose:'right',label:'看向画右'};
}

export function neutralBridge(s){
  const span=distance(s.a,s.b);
  if(span<0.35)throw Error('演员轴未定。先分开 A 与 B，再插入中性镜。');
  const dx=(s.b.x-s.a.x)/span,dy=(s.b.y-s.a.y)/span;
  // Each candidate lies beyond one actor, along the line away from the other.
  function candidate(origin,ux,uy){
    const reach=(value,unit,max)=>Math.abs(unit)<1e-10?Infinity:(unit>0?max-value:-value)/unit;
    const clearance=Math.min(reach(origin.x,ux,width),reach(origin.y,uy,height));
    if(clearance<8)return null;
    const travel=Math.min(24,clearance);
    return point(clamp(origin.x+ux*travel,0,width),clamp(origin.y+uy*travel,0,height));
  }
  const candidates=[candidate(s.a,-dx,-dy),candidate(s.b,dx,dy)].filter(Boolean);
  if(!candidates.length)throw Error('动作轴两端可用距离都不足 0.8 米。向舞台内侧移动演员后再试。');
  candidates.sort((a,b)=>distance(a,s.c)-distance(b,s.c));
  return {...clone(s),id:uid(),title:'轴上过渡',note:'摄影机沿 A→B 动作轴拍摄，过渡到下一机位。',seconds:2,lens:24,aim:'both',reset:false,c:candidates[0]};
}
