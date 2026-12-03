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
   const start=.165+i*.116,end=start+.110;
   const edge=(u)=>{const wave=Math.max(.01,Math.sin((u-.09)/.91*Math.PI));return xy(u-.107*wave,sign*(.76+(sign<0?18.3:14.1)*wave**.68));};
   const p=[xy(start,sign*.49),xy(end,sign*.49),edge(end),edge((end+start)/2),edge(start)];
   regions.push({id:'F'+String(regions.length+1).padStart(2,'0'),name:(sign<0?'上羽':'下羽')+' '+(i+1),wood:palette[(i+(sign>0?2:0))%palette.length],grain:sign<0?34+i*2:143-i*3,points:p});
  }
 }
 regions.push({id:'F15',name:'羽轴',wood:'maple',grain:154,points:[xy(0,-.35),xy(.3,-.36),xy(.94,-.31),xy(.992,-.14),xy(.992,.14),xy(.94,.31),xy(.3,.36),xy(0,.35)]});
 return {format:'veneer-pairs/1',name:'鸟羽习作',base:'walnut',baseGrain:3,back:false,cal:{...config},regions};
}
function polygonError(p){
 if(!Array.isArray(p)||p.length<3||p.length>96)return '每片需要 3 至 96 个不同顶点。';
 if(p.some(v=>!Array.isArray(v)||v.length!==2||!v.every(Number.isFinite)||v[0]<1||v[0]>W-1||v[1]<1||v[1]>H-1))return '顶点必须在板边内至少 1 mm。';
 if(p.some((v,i)=>Math.hypot(v[0]-p[(i+1)%p.length][0],v[1]-p[(i+1)%p.length][1])<.02))return '相邻顶点需要至少相距 0.02 mm。';
 if(g.crossing(p)||Math.abs(g.area(p))<.1)return '轮廓自交或面积太小，请调整顶点。';
 return '';
}
function validate(s){
 if(!s||s.format!=='veneer-pairs/1'||typeof s.name!=='string'||s.name.trim().length===0||s.name.length>40||!Object.hasOwn(species,s.base)||typeof s.back!=='boolean')throw Error('作品格式或名称无效。');
 const number=(n,min,max)=>typeof n==='number'&&Number.isFinite(n)&&n>=min&&n<=max;
 if(!number(s.baseGrain,0,179))throw Error('底板纹向需要在 0–179°。');
 const c=s.cal;
 if(!c||![c.baseT,c.inlayT].every(n=>number(n,.05,5))||!number(c.spacer,0,5)||!number(c.angle,0,45)||!number(c.kerf,.01,2)||!['normal','horizontal'].includes(c.plane)||!['base','insert'].includes(c.stack)||!['out','in'].includes(c.slope)||!['back','front'].includes(c.flush)||!(c.observation===null||number(c.observation,-4,4))) throw Error('试片参数超出支持范围。');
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
function issues(s){
 const f=g.fit(s.cal),c=s.cal,results=[];
 // Profiles on all four physical faces, measured from the top entry centreline.
 const upper=c.stack==='base'?c.baseT:c.inlayT,lower=c.stack==='base'?c.inlayT:c.baseT;
 const slope=(c.slope==='out'?1:-1)*Math.tan(c.angle*Math.PI/180);
 const holeDepths=c.stack==='base'?[0,upper]:[upper+c.spacer,upper+c.spacer+lower];
 const inlayDepths=c.stack==='base'?[upper+c.spacer,upper+c.spacer+lower]:[0,upper];
 for(const r of s.regions){
  for(const d of [...holeDepths.map(z=>z*slope+f.k/2),...inlayDepths.map(z=>z*slope-f.k/2)]){
   const i=g.offsetIssue(r.points,d);
   if(i!==null){results.push({id:r.id,index:i,point:r.points[i]});break;}
  }
 }
 return results;
}
Object.assign(out,{W,H,species,config,round,feather,validate,polygonError,issues});
})(typeof module==='undefined'?window.VeneerModel:module.exports,typeof module==='undefined'?window.VeneerGeometry:require('./geometry.js'));
