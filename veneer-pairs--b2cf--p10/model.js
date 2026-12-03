(function(out,g){
const W=136,H=84, species={walnut:['胡桃木','Walnut','#60412e'],maple:['枫木','Maple','#ddb986'],cherry:['樱桃木','Cherry','#ac6741'],ash:['白蜡木','Ash','#b5986f']};
const config={baseT:.8,inlayT:.6,spacer:0,angle:12,kerf:.14,plane:'horizontal',stack:'base',slope:'out',flush:'back',observation:null};
const round=n=>Math.round(n*100)/100;
function feather(){
 const regions=[],palette=['ash','maple','cherry','maple','ash','cherry','maple'];
 const xy=(u,v)=>[round(16+104*u+.432*v),round(68-50*u+.902*v)];
 for(const sign of [-1,1]){
  const n=7;
  for(let i=0;i<n;i++){
   const start=.165+i*.116,end=start+.103;
   const edge=(u)=>{const wave=Math.max(.01,Math.sin((u-.09)/.91*Math.PI));return xy(u-.107*wave,sign*(.76+(sign<0?18.3:14.1)*wave**.68));};
   const p=[xy(start,sign*1.42),xy(end,sign*1.42),edge(end),edge((end+start)/2),edge(start)];
   regions.push({id:'F'+String(regions.length+1).padStart(2,'0'),name:(sign<0?'上羽':'下羽')+' '+(i+1),wood:palette[(i+(sign>0?2:0))%palette.length],grain:sign<0?34+i*2:143-i*3,points:p});
  }
 }
 regions.push({id:'F15',name:'羽轴',wood:'maple',grain:154,points:[xy(0,-.35),xy(.3,-.36),xy(.94,-.31),xy(.992,-.14),xy(.992,.14),xy(.94,.31),xy(.3,.36),xy(0,.35)]});
 return {format:'veneer-pairs/1',name:'鸟羽习作',base:'walnut',baseGrain:3,back:false,cal:{...config},trials:[],regions};
}
function polygonError(p){
 if(!Array.isArray(p)||p.length<3||p.length>96)return '每片需要 3 至 96 个不同顶点。';
 if(p.some(v=>!Array.isArray(v)||v.length!==2||!v.every(Number.isFinite)||v[0]<1||v[0]>W-1||v[1]<1||v[1]>H-1))return '顶点必须在板边内至少 1 mm。';
 if(p.some((v,i)=>Math.hypot(v[0]-p[(i+1)%p.length][0],v[1]-p[(i+1)%p.length][1])<.02))return '相邻顶点需要至少相距 0.02 mm。';
 if(g.crossing(p)||Math.abs(g.area(p))<.1)return '轮廓自交或面积太小，请调整顶点。';
 return '';
}
const number=(n,min,max)=>typeof n==='number'&&Number.isFinite(n)&&n>=min&&n<=max;
const conditionsKeys=Object.keys(config).filter(k=>k!=='observation');
function checkConditions(c){
 return c&&[c.baseT,c.inlayT].every(n=>number(n,.05,5))&&number(c.spacer,0,5)&&number(c.angle,0,45)&&number(c.kerf,.01,2)&&['normal','horizontal'].includes(c.plane)&&['base','insert'].includes(c.stack)&&['out','in'].includes(c.slope)&&['back','front'].includes(c.flush);
}
function capture(c,observed,label,at){
 const conditions=Object.fromEntries(conditionsKeys.map(k=>[k,c[k]]));
 return {conditions,observed,predicted:g.fit(c).gap,label,at};
}
function residual(t){return t.observed-t.predicted;}
function trend(trials){
 if(trials.length<2)return '需两次读数比较绝对残差。';
 const a=Math.abs(residual(trials.at(-2))),b=Math.abs(residual(trials.at(-1)));
 const diff=b-a;
 return Math.abs(diff)<.0005?'最近两次绝对残差持平（精度 0.001 mm）。':
  '相较上次，绝对残差'+(diff<0?'缩小 ':'增大 ')+Math.abs(diff).toFixed(3)+' mm。';
}
function conditionsText(c){
 return '底板 '+c.baseT+' / 嵌片 '+c.inlayT+' / 垫片 '+c.spacer+' mm · '+(c.stack==='base'?'底板在上':'嵌片在上')+' · '+(c.flush==='back'?'胶面齐平':'表面齐平')+' · '+c.angle+'° 向'+(c.slope==='out'?'外':'内')+' · '+(c.plane==='normal'?'法向':'水平')+'切缝 '+c.kerf+' mm';
}
function validate(s){
 if(!s||s.format!=='veneer-pairs/1'||typeof s.name!=='string'||s.name.trim().length===0||s.name.length>40||!Object.hasOwn(species,s.base)||typeof s.back!=='boolean')throw Error('作品格式或名称无效。');
 if(!number(s.baseGrain,0,179))throw Error('底板纹向需要在 0–179°。');
 const c=s.cal;
 if(!checkConditions(c)||!(c.observation===null||number(c.observation,-4,4)))throw Error('试片参数超出支持范围。');
 if(!Object.hasOwn(s,'trials'))s.trials=c.observation===null?[]:[capture(c,c.observation,'旧版作品读数',null)];
 if(!Array.isArray(s.trials)||s.trials.length>256)throw Error('单个作品最多保存 256 次试片。');
 for(const t of s.trials){
  if(!t||!checkConditions(t.conditions)||!number(t.observed,-4,4)||!Number.isFinite(t.predicted)||Math.abs(t.predicted-g.fit(t.conditions).gap)>1e-8||
     typeof t.label!=='string'||t.label.length>32||!(t.at===null||typeof t.at==='string'&&t.at.length<=30&&Number.isFinite(Date.parse(t.at))))throw Error('试片历史的条件、预测或读数无效。');
 }
 if(!Array.isArray(s.regions)||s.regions.length>40)throw Error('一块板最多 40 片。');
 const ids=new Set();
 for(let i=0;i<s.regions.length;i++){
  const r=s.regions[i];
  if(!r||typeof r.id!=='string'||!/^F[0-9]{2,5}$/.test(r.id)||ids.has(r.id)||typeof r.name!=='string'||!r.name.trim()||r.name.length>28||!Object.hasOwn(species,r.wood)||!number(r.grain,0,179))throw Error('嵌片编号、名称、材种或纹向无效。');
  ids.add(r.id);
  const err=polygonError(r.points);if(err)throw Error(r.id+' · '+err);
  if(s.regions.slice(0,i).some(prev=>g.overlap(prev.points,r.points)))throw Error(r.id+' 与已有嵌片重叠或相接。');
 }
 return s;
}
const faceNames={'base-top':'底板上表面','base-bottom':'底板下表面','insert-top':'嵌片上表面','insert-bottom':'嵌片下表面'};
const kindNames={merge:'孔壁融合',touch:'孔壁相接','boundary-break':'板边破出','boundary-touch':'板边相接',self:'偏移轮廓退化'};
function warnText(w,back=false){
 const ids=w.other?w.id+' / '+w.other:w.id;
 const [x,y]=w.point;
 return ids+' · '+faceNames[w.face]+' · '+kindNames[w.kind]+' · ('+(back?W-x:x).toFixed(2)+', '+y.toFixed(2)+') mm';
}
function bounds(p){
 return p.reduce((b,[x,y])=>[Math.min(b[0],x),Math.min(b[1],y),Math.max(b[2],x),Math.max(b[3],y)],[Infinity,Infinity,-Infinity,-Infinity]);
}
function issues(s){
 const f=g.fit(s.cal),c=s.cal,results=[],epsilon=1e-8;
 const upper=c.stack==='base'?c.baseT:c.inlayT;
 const lowerStart=upper+c.spacer;
 const slope=(c.slope==='out'?1:-1)*Math.tan(c.angle*Math.PI/180);
 const baseStart=c.stack==='base'?0:lowerStart,insertStart=c.stack==='insert'?0:lowerStart;
 const faces=[['base-top',baseStart,f.k/2],['base-bottom',baseStart+c.baseT,f.k/2],
              ['insert-top',insertStart,-f.k/2],['insert-bottom',insertStart+c.inlayT,-f.k/2]];
 for(const [face,z,half] of faces){
  const previous=[];
  for(const r of s.regions){
   const d=z*slope+half;
   const broken=g.offsetIssue(r.points,d);
   if(broken!==null){results.push({kind:'self',id:r.id,face,index:broken,point:r.points[broken]});continue;}
   const ring=g.offset(r.points,d),box=bounds(ring);
   const margins=ring.map(([x,y])=>Math.min(x,W-x,y,H-y));
   const margin=Math.min(...margins);
   if(margin<=epsilon){
    const index=margins.indexOf(margin);
    results.push({kind:margin < -epsilon?'boundary-break':'boundary-touch',id:r.id,face,index,point:ring[index]});
   }
   if(!face.startsWith('base-'))continue;
   for(const prev of previous){
    const a=box,b=prev.box;
    if(a[0]>b[2]+epsilon||a[2]<b[0]-epsilon||a[1]>b[3]+epsilon||a[3]<b[1]-epsilon)continue;
    const hit=g.ringContact(prev.ring,ring);
    if(hit)results.push({...hit,id:prev.id,other:r.id,face});
   }
   previous.push({id:r.id,ring,box});
  }
 }
 return results;
}
Object.assign(out,{W,H,species,config,round,feather,validate,polygonError,issues,warnText,capture,residual,trend,conditionsText});
})(typeof module==='undefined'?window.VeneerModel:module.exports,typeof module==='undefined'?window.VeneerGeometry:require('./geometry.js'));
