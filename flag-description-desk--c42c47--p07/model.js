"use strict";
const cols = [..."CDEFGH"];
const names = {C:"相对位置", D:"地物", E:"外观／第二地物", F:"尺寸／组合", G:"旗标位置", H:"其他信息"};
const common = {"2.6":"石群","2.4":"巨石","3.7":"沼泽","1.12":"洼地","5.2":"小径","5.8":"石墙","4.9":"独立树","2.1":"岩壁","3.1":"湖泊","11.1NW":"西北侧","11.1S":"南侧","11.1SE":"东南侧","11.1N":"北侧","10.1":"交叉","10.2":"交汇","14.3":"自行定向至终点","start":"起点"};
const clean = s => typeof s==="string" && s.trim() && s.length<=64 && !/[\r\n\x00-\x1f]/.test(s);
function check(ok,msg){if(!ok)throw Error(msg)}
function allowed(col,id){const s=SYMBOLS[id];return Object.hasOwn(SYMBOLS,id) && (s.col===col || col==="E" && s.col==="D" || col==="all" && s.col==="Z")}
function dim(s){return typeof s==="string" && /^\d+(?:[.,]\d+)?(?:\s*[/×x|–-]\s*\d+(?:[.,]\d+)?){0,2}$/.test(s) && s.length<=15}
function label(id,p,lang=p.layout.lang){return lang==="en"?SYMBOLS[id]?.en||id:p.words[id]||common[id]||SYMBOLS[id]?.zh||id}
function validate(p){
 check(p && p.format==="flagdesk/1" && p.standard==="2018","仅支持 Flagdesk 1 / IOF 2018 工程");
 check(clean(p.title) && Array.isArray(p.controls) && p.controls.length<=1000 && Array.isArray(p.routes) && p.routes.length && p.routes.length<=60,"工程标题、检查点或路线数量不合法");
 const byId=new Set(),codes=new Set(),rids=new Set();
 for(const c of p.controls){
  check(c && clean(c.id) && !byId.has(c.id) && ["start","normal","finish"].includes(c.kind),"检查点标识或类型错误");byId.add(c.id);
  if(c.kind==="normal"){check(typeof c.code==="string" && /^[0-9A-Za-z-]{1,6}$/.test(c.code) && !codes.has(c.code),"点号重复或无效");codes.add(c.code)}
  check(c.box && typeof c.box==="object" && !Array.isArray(c.box),"缺少说明栏");
  for(const [k,v] of Object.entries(c.box)){check(k==="size"?dim(v):typeof v==="string" && (cols.includes(k)||k==="all") && allowed(k,v),"不支持的说明栏 "+k+" / "+v)}
  check(!(c.box.F && c.box.size),"F 栏尺寸与符号冲突");check(c.kind==="finish"?Object.keys(c.box).every(k=>k==="all"):!c.box.all,"整行说明仅限终点");
 }
 for(const r of p.routes){
  check(r && clean(r.id) && !rids.has(r.id) && clean(r.name) && Number.isInteger(r.scale) && r.scale>=100 && r.scale<=1000000 && Array.isArray(r.visits) && r.visits.length<=500 && r.visits.every(id=>byId.has(id)),"路线、比例尺或访问引用错误"); rids.add(r.id);
 }
 check(p.words && typeof p.words==="object" && !Array.isArray(p.words) && Object.entries(p.words).every(([k,v])=>Object.hasOwn(SYMBOLS,k)&&clean(v)&&v.length<=24),"词表条目需匹配合法符号且限 24 字");
 check(p.layout && [5,6,7].includes(p.layout.mm)&&["A4","A5"].includes(p.layout.paper)&&["left","top"].includes(p.layout.bind)&&["en","zh"].includes(p.layout.lang),"版式参数不合法");return p;
}
function parsePpen(text){
 const doc=new DOMParser().parseFromString(text,"application/xml");const root=doc.documentElement;
 check(root.tagName==="course-scribe-event"&&!doc.querySelector("parsererror"),"无法解析 Purple Pen XML");
 const event=root.querySelector(":scope > event");
 check(event?.querySelector("standards")?.getAttribute("description")==="2018","仅支持明确声明 2018 的线性赛事");
 const nodes=sel=>[...root.querySelectorAll(":scope > "+sel)];
 const links=new Map(),controls=[],routes=[];
 for(const e of nodes("course-control")){
  const id=e.getAttribute("id");check(!links.has(id),"重复访问编号 "+id);
  check([...e.attributes].every(a=>["id","control"].includes(a.name)) && [...e.children].every(a=>["next","number-location"].includes(a.tagName)) && e.querySelectorAll("next").length<=1,"访问 "+id+" 含分岔、换图或未支持的指令");
  links.set(id,e);
 }
 for(const e of nodes("control")){
  const box={};const kind=e.getAttribute("kind"),id=e.getAttribute("id");
  for(const d of e.querySelectorAll("description")){
   const k=d.getAttribute("box"),v=d.getAttribute("iof-2004-ref");check(!Object.hasOwn(box,k)&&!(k==="F"&&box.size),"不支持同栏多项 "+id+"/"+k);
   if(v)box[k]=v;else{check(k==="F"&&dim(d.textContent.trim()),"未识别的栏内文字 "+id+"/"+k);box.size=d.textContent.trim()}
  }
  check([...e.children].every(n=>["code","location","description","punch-pattern","gaps","circle-gaps"].includes(n.tagName)),"检查点 "+id+" 有未支持的扩展说明");
  controls.push({id,kind,code:e.querySelector("code")?.textContent||"",box});
 }
 const controlIds=new Set(controls.map(c=>c.id));
 for(const e of nodes("course")){
  check(e.getAttribute("kind")==="normal" && !e.querySelector("variation,relay,map-exchange"),"不支持积分、分岔或换图路线");
  const routeName=e.querySelector("name")?.textContent||e.getAttribute("id");
  const routeLabel="路线 "+routeName;
  const visits=[],seen=new Set();
  const first=e.querySelectorAll(":scope > first");
  check(first.length===1,routeLabel+" 需要一个起始访问");
  let ref=first[0].getAttribute("course-control");
  check(clean(ref),routeLabel+" 的起始访问缺少有效目标编号");
  let source="起始访问";
  while(true){
   check(links.has(ref),routeLabel+" · "+source+" 指向不存在的访问 "+ref);
   check(!seen.has(ref),routeLabel+" · "+source+" 指向已访问的 "+ref+"（循环）");
   seen.add(ref);
   const link=links.get(ref);
   const controlId=link.getAttribute("control");
   check(controlIds.has(controlId),routeLabel+" · 访问 "+ref+" 的检查点编号无效");
   visits.push(controlId);
   const next=link.querySelector(":scope > next");
   if(!next)break;
   source="访问 "+ref;
   ref=next.getAttribute("course-control");
   check(clean(ref),routeLabel+" · "+source+" 的 next 缺少有效目标编号");
  }
  routes.push({id:e.getAttribute("id"),name:e.querySelector("name")?.textContent,scale:Number(e.querySelector("options")?.getAttribute("print-scale")||event.querySelector("map")?.getAttribute("scale")),visits});
 }
 return validate({format:"flagdesk/1",standard:"2018",title:event.querySelector("title")?.textContent,controls,routes,words:{},layout:{mm:6,bind:"left",paper:"A4",lang:"zh"}});
}
function sample(){
 const controls=[["s","start","",{D:"1.12"}],["a","normal","31",{D:"2.6",G:"11.1NW"}],["b","normal","34",{D:"2.4",size:"2.5",G:"11.1S"}],["c","normal","38",{D:"5.2",E:"5.2",F:"10.2"}],["d","normal","42",{D:"3.7",G:"11.1SE"}],["e","normal","47",{D:"5.8",G:"11.1N"}],["z","finish","",{all:"14.3"}]].map(([id,kind,code,box])=>({id,kind,code,box}));
 return validate({format:"flagdesk/1",standard:"2018",title:"北岭森林定向日",controls,routes:[{id:"r1",name:"山脊线",scale:10000,visits:[..."sabcdaez"]},{id:"r2",name:"溪谷线",scale:7500,visits:[..."sdcaz"]}],layout:{mm:6,bind:"left",paper:"A4",lang:"zh"},words:{}});
}
function sequence(p,r){
 let n=0;const byId=new Map(p.controls.map(c=>[c.id,c]));
 return r.visits.map((id,i)=>{const c=byId.get(id);return {c,i,num:c.kind==="normal"?++n:null}});
}
function phrase(p,c){
 const pieces=[];const b=c.box;const en=p.layout.lang==="en";
 if(c.kind==="finish")return b.all?label(b.all,p):en?"Finish":"终点";
 const junction=b.D && b.E && ["10.1","10.2"].includes(b.F);
 for(const k of ["C","D","E","F","size","G","H"]){
  if(!b[k])continue;
  if(junction && k==="D"){
   const main=label(b.D,p),other=label(b.E,p);
   const type=label(b.F,p);
   pieces.push(en?(main+" / "+other+" "+type):(b.E===b.D?"两处"+main:main+"与"+other)+"的"+type+"处");
  }else if(!junction || !["E","F"].includes(k))pieces.push(k==="size"?b.size+" m":label(b[k],p));
 }
 return pieces.join(en?" · ":" · ") || (en?"No description":"未填写说明");
}


function routeProof(p,r){
 const rows=sequence(p,r);
 const issues=[];
 for(const [kind,name,edge] of [["start","起点",0],["finish","终点",rows.length-1]]){
  const hits=rows.filter(row=>row.c.kind===kind);
  if(!hits.length)issues.push((kind==="start"?"首位":"末位")+"缺少"+name);
  for(const hit of hits){
   if(hit.i!==edge)issues.push("访问 "+(hit.i+1)+" 的"+name+"应在"+(kind==="start"?"首位":"末位"));
  }
 }
 if(!rows.some(row=>row.num))issues.push("全线没有普通打点");
 return {issues,labels:rows.map(({c})=>c.kind==="start"?"起点":c.kind==="finish"?"终点":c.code)};
}
