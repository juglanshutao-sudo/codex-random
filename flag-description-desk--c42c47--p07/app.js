"use strict";
const $=id=>document.getElementById(id);
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let project=sample(), rid="r1", index=1, mode="sym", stack=[];
const route=()=>project.routes.find(r=>r.id===rid)||project.routes[0];
const selected=()=>project.controls.find(c=>c.id===route().visits[index]);
const snap=()=>JSON.stringify(project);
const say=s=>{$("status").textContent=s};
function write(action,change){
 const before=snap(),oldRid=rid,oldIndex=index;
 try{change();validate(project);if(snap()===before)return;project.log=[...(project.log||[]),action].slice(-75);stack.push({before,rid:oldRid,index:oldIndex});if(stack.length>60)stack.shift();render();say(action)}
 catch(e){project=JSON.parse(before);rid=oldRid;index=oldIndex;say(e.message);if($("modal").open){const el=$("mError");if(el)el.textContent=e.message}render()}
}
function noteUses(id){return project.routes.flatMap(r=>{const list=sequence(project,r).filter(x=>x.c.id===id).map(x=>x.num??(x.c.kind==="start"?"起":"终"));return list.length?[r.name+" ["+list.join("、")+"]"]:[]}).join(" · ")}
function glyph(id){
 if(!Object.hasOwn(SYMBOLS,id))return "";
 return '<svg aria-hidden="true" viewBox="'+(SYMBOLS[id].col==="Z"?"-800 -100 1600 200":"-100 -100 200 200")+'">'+SYMBOLS[id].g+'</svg>';
}
function table(rows,view,active=false){
 const symbol=view==="sym",en=project.layout.lang==="en";
 let out='<table class="grid '+(symbol?'symbols':'narrative')+'"><colgroup>'+ (symbol?"<col>".repeat(8):'<col style="width:10%"><col style="width:14%"><col>')+'</colgroup><thead><tr>';
 out+=(symbol?[..."ABCDEFGH"]:(en?["No.","Code","Description"]:["序","点号","地物与旗标位置"])).map(k=>"<th>"+k+"</th>").join("")+"</tr></thead><tbody>";
 for(const {c,i,num} of rows){
  const at=active?' data-i="'+i+'" tabindex="0" aria-label="'+esc((num||"")+ " "+(c.code||c.kind))+'" class="'+(i===index?"pick":"")+'"':"";
  out+="<tr"+at+">";
  if(symbol && c.kind==="finish"){out+='<td colspan="8">'+(glyph(c.box.all)||"◎")+"</td>"}
  else{
   out+="<td>"+(c.kind==="start"?(symbol?glyph("start"):"△"):c.kind==="finish"?"◎":num)+"</td><td>"+'<span class="cellval" style="--chars:'+String(c.code||"").length+'">'+esc(c.code)+"</span></td>";
   out+=symbol?cols.map(k=>"<td>"+(k==="F" && c.box.size?'<span class="cellval" style="--chars:'+c.box.size.length+'">'+esc(c.box.size)+"</span>":glyph(c.box[k]))+"</td>").join(""):'<td class="words">'+esc(phrase(project,c))+"</td>";
  }
  out+="</tr>";
 }
 return out+"</tbody></table>";
}
const opt=(value,text,chosen)=>'<option value="'+esc(value)+'"'+(String(value)===String(chosen)?" selected":"")+'>'+esc(text)+'</option>';
const field=(id,title,options,val)=>'<label class="field">'+esc(title)+'<select id="'+id+'">'+options.map(x=>opt(x[0],x[1],val)).join("")+"</select></label>";
function render(){
 const r=route();rid=r.id;index=Math.max(0,Math.min(index,r.visits.length-1));const c=selected(),rows=sequence(project,r);
 $("eventTitle").textContent=project.title;
 $("facts").textContent=project.routes.length+" 条路线　/　"+project.controls.filter(c=>c.kind==="normal").length+" 个检查点　/　IOF 2018";
 $("undo").disabled=!stack.length;
 $("routes").innerHTML=project.routes.map((a,i)=>'<button class="rbtn '+(a===r?"active":"")+'" data-r="'+esc(a.id)+'"><span class="rno">'+String(i+1).padStart(2,"0")+'</span><span><strong>'+esc(a.name)+'</strong><small>'+sequence(project,a).filter(v=>v.num).length+' 次打点</small></span></button>').join("");
 $("routes").querySelectorAll("button").forEach(b=>b.onclick=()=>{rid=b.dataset.r;index=Math.max(0,route().visits.findIndex(id=>project.controls.find(c=>c.id===id)?.kind==="normal"));render()});
 const prefs={mm:["格宽",[[5,"5 mm"],[6,"6 mm"],[7,"7 mm"]]],paper:["纸张",[["A4","A4"],["A5","A5"]]],bind:["装订",[["left","左侧"],["top","顶部"]]],lang:["文字语言",[["zh","中文"],["en","English"]]]};
 $("settings").innerHTML=Object.entries(prefs).map(([k,[name,opts]])=>field("s-"+k,name,opts,project.layout[k])).join("");
 for(const [k,[name]] of Object.entries(prefs))$("s-"+k).onchange=e=>write("调整"+name+" → "+e.target.selectedOptions[0].text,()=>project.layout[k]=k==="mm"?Number(e.target.value):e.target.value);
 for(const k of ["sym","txt"]){$(k).classList.toggle("on",mode===k);$(k).setAttribute("aria-pressed",String(mode===k))}
 $("preview").innerHTML='<article class="sheet '+project.layout.bind+'"><div class="sheetmeta"><span>IOF 2018</span><span>'+project.layout.mm+' MM</span></div><h3>'+esc(r.name)+'</h3><p>'+esc(project.title)+'　/　1∶'+r.scale+'</p>'+table(rows,mode,true)+(rows.length?"":'<p class="blank">从「编辑访问顺序」添加第一个检查点。</p>')+'</article>';
 $("preview").querySelectorAll("tr[data-i]").forEach(tr=>{const pick=()=>{index=Number(tr.dataset.i);render()};tr.onclick=pick;tr.onkeydown=e=>{if(["Enter"," "].includes(e.key)){e.preventDefault();pick();$("preview").querySelector('[data-i="'+index+'"]').focus()}}});
 $("editor").innerHTML=c?'<div class="pointhead"><b>'+esc(c.code||(c.kind==="start"?"△":"◎"))+'</b><span>'+(c.kind==="normal"?"点号":c.kind==="start"?"起点":"终点")+'</span></div><p class="usage">'+esc(noteUses(c.id))+'</p><div class="fields" id="fields"></div><p class="readback"><small>文字卡读法</small>'+esc(phrase(project,c))+'</p>':'<p class="help">路线暂无访问。</p>';
 if(c){
  const ks=c.kind==="finish"?["all"]:cols;
  $("fields").innerHTML=ks.map(k=>field("box-"+k,(names[k]?k+" · "+names[k]:"终点方式"),[["","—"]].concat(Object.keys(SYMBOLS).filter(id=>allowed(k,id)).map(id=>[id,label(id,project,"zh")+" / "+id])),c.box[k])).join("")+(c.kind==="finish"?"":'<label class="field wide">F · 尺寸（米）<input id="size" placeholder="例如 2.5 或 3×4" value="'+esc(c.box.size||"")+'"></label>');
  ks.forEach(k=>{$("box-"+k).onchange=e=>{const v=e.target.value;write((c.code||c.kind)+" · "+k+"　"+(c.box[k]||"空")+" → "+(v||"空")+"　"+noteUses(c.id),()=>{if(v){c.box[k]=v;if(k==="F")delete c.box.size}else delete c.box[k]})}});
  if($("size"))$("size").onchange=e=>{const v=e.target.value.trim();write((c.code||c.kind)+" · 尺寸 "+(c.box.size||"空")+" → "+(v||"空")+"　"+noteUses(c.id),()=>{if(v){c.box.size=v;delete c.box.F}else delete c.box.size})};
 }
 $("change").textContent=project.log?.at(-1)||"当前工程尚无改动。";
}
function show(html){$("modalbody").innerHTML=html+'<p id="mError" role="alert"></p>';if(!$("modal").open)$("modal").showModal()}
const close=()=>$("modal").close();
function newEvent(){
 show('<h2>建立空白赛事</h2><div class="modalgrid"><label class="field">赛事名称<input id="ename" maxlength="64"></label></div><button id="createEvent">建立工程</button>');
 $("createEvent").onclick=()=>{const title=$("ename").value.trim();if(!clean(title))return $("mError").textContent="请输入赛事名称";write("建立赛事 "+title,()=>{project={...sample(),title,controls:[],routes:[{id:"r1",name:"路线 1",scale:10000,visits:[]}]};rid="r1";index=0});close();editVisits()};
}
function newRoute(){
 show('<h2>新建路线</h2><div class="modalgrid"><label class="field">路线名称<input id="rname" maxlength="64"></label><label class="field">比例尺分母<input type="number" id="rscale" value="10000" min="100" max="1000000"></label></div><button id="createRoute">建立路线</button>');
 $("createRoute").onclick=()=>{const name=$("rname").value.trim(),scale=Number($("rscale").value);if(!clean(name)||!Number.isInteger(scale)||scale<100||scale>1000000||project.routes.length>=60)return $("mError").textContent="检查路线名、整数比例尺及 60 条上限";write("建立路线 "+name,()=>{rid=uid("r",project.routes);project.routes.push({id:rid,name,scale,visits:[]});index=0});editVisits()};
}
function uid(prefix,items){let i=1;while(items.some(c=>c.id===prefix+i))i++;return prefix+i}
function editVisits(){
 const r=route(),rows=sequence(project,r);
 show('<h2>'+esc(r.name)+' · 访问顺序</h2><ol class="seq">'+rows.map(({c,i,num})=>'<li><span>'+esc((num??"—")+"　"+(c.code||(c.kind==="start"?"起点":"终点"))+"　"+phrase(project,c))+'</span><button aria-label="上移访问 '+(i+1)+'" data-m="-1" data-i="'+i+'" '+(i===0?"disabled":"")+'>↑</button><button aria-label="下移访问 '+(i+1)+'" data-m="1" data-i="'+i+'" '+(i===rows.length-1?"disabled":"")+'>↓</button><button aria-label="移除访问 '+(i+1)+'" data-m="0" data-i="'+i+'">×</button></li>').join("")+'</ol><div class="modalgrid">'+field("appendPoint","从共用点库追加",project.controls.map(c=>[c.id,(c.code||c.kind)+"　"+phrase(project,c)]),"")+'</div><div class="actions"><button id="append" '+(!project.controls.length?"disabled":"")+'>追加访问</button><button id="makePoint">建立新点…</button><button id="done">完成</button></div>');
 const names=vis=>vis.map(id=>{const c=project.controls.find(k=>k.id===id);return c.code||(c.kind==="start"?"△":"◎")}).join(" › ");
 function modify(vis){write(r.name+"　"+names(r.visits)+" → "+names(vis),()=>{r.visits=vis});editVisits()}
 document.querySelectorAll("[data-m]").forEach(b=>b.onclick=()=>{const i=Number(b.dataset.i),m=Number(b.dataset.m),v=[...r.visits];if(m)[v[i],v[i+m]]=[v[i+m],v[i]];else v.splice(i,1);modify(v)});
 $("append").onclick=()=>modify([...r.visits,$("appendPoint").value]);$("makePoint").onclick=makePoint;$("done").onclick=close;
}
function makePoint(){
 show('<h2>建立并追加检查点</h2><div class="modalgrid">'+field("kind","类型",[["normal","检查点"],["start","起点"],["finish","终点"]],"normal")+'<label class="field">点号<input id="newcode" maxlength="6"></label></div><button id="confirmPoint">建立并追加</button>');
 $("kind").onchange=()=>{$("newcode").disabled=$("kind").value!=="normal"};
 $("confirmPoint").onclick=()=>{const kind=$("kind").value,code=kind==="normal"?$("newcode").value.trim():"",id=uid("c",project.controls);
 if(kind==="normal"&&(!/^[0-9A-Za-z-]{1,6}$/.test(code)||project.controls.some(c=>c.code===code)))return $("mError").textContent="点号须为唯一的 1–6 位字母、数字或连字符";
 write("建立 "+(code||kind)+" → "+route().name,()=>{project.controls.push({id,kind,code,box:kind==="finish"?{all:"14.3"}:{}});route().visits.push(id);index=route().visits.length-1});editVisits()};
}
function download(name,data){const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),3000)}
function importFile(f){
 if(!f)return;
 if(f.size>2500000){say("文件超过 2.5 MB");return}
 f.text().then(t=>{
  const p=/\.ppen$/i.test(f.name)?parsePpen(t):validate(JSON.parse(t));check(p.log===undefined || Array.isArray(p.log)&&p.log.length<=75&&p.log.every(x=>typeof x==="string"&&x.length<=20000),"改动记录损坏");
  stack.push({before:snap(),rid,index});if(stack.length>60)stack.shift();project=p;rid=p.routes[0].id;index=Math.max(0,route().visits.findIndex(id=>p.controls.find(c=>c.id===id)?.kind==="normal"));render();say("已打开 "+f.name+" · "+p.routes.length+" 条路线"+(/\.ppen$/i.test(f.name)?"。坐标、地图、圈隙、打孔图案和地图上的排版不导入。":""));
 }).catch(e=>say("导入失败 · "+e.message));
}
function dictionary(){
 show('<h2>俱乐部词表与预设</h2><p class="help">词表按符号编号替换中文读法；预设包含格宽、纸张、装订及语言。</p><div class="modalgrid">'+field("wordKey","选择符号",Object.keys(SYMBOLS).map(id=>[id,id+"　"+label(id,project,"zh")]),selected()?.box.D||"2.6")+'<label class="field">中文读法（清空可恢复默认）<input id="wordValue" maxlength="24"></label></div><div class="actions"><button id="setWord">应用读法</button><button id="exportPreset">保存词表与预设</button></div><label class="field">导入词表与预设<input id="presetFile" type="file" accept=".json"></label>');
 const load=()=>{$("wordValue").value=project.words[$("wordKey").value]||""};load();$("wordKey").onchange=load;
 $("setWord").onclick=()=>{const k=$("wordKey").value,v=$("wordValue").value.trim();write("词表 "+k+" → "+(v||"默认"),()=>{if(v)project.words[k]=v;else delete project.words[k]});dictionary()};
 $("exportPreset").onclick=()=>download("club.preset.json",{format:"flagdesk-preset/1",words:project.words,layout:project.layout});
 $("presetFile").onchange=async e=>{try{const f=e.target.files[0];if(!f)return;check(f.size<100000,"预设文件过大");const v=JSON.parse(await f.text());check(v.format==="flagdesk-preset/1","未识别的预设");validate({...project,words:v.words,layout:v.layout});write("载入俱乐部词表与预设",()=>{project.words=v.words;project.layout=v.layout});close()}catch(err){$("mError").textContent=err.message}};
}
function printReview(){
 const proofs=project.routes.map(r=>({r,...routeProof(project,r)}));
 const count=proofs.filter(row=>row.issues.length).length;
 show('<h2>印前核对</h2><p class="help">'+esc(project.title)+' · '+project.layout.paper+' · '+project.layout.mm+' mm · '+(project.layout.bind==="top"?"顶部":"左侧")+'装订</p>'+
  proofs.map(({r,issues,labels})=>'<section class="proofRoute"><h3>'+esc(r.name)+' <small>'+ (issues.length?"草稿 · "+issues.length+" 项待核对":"起终顺序完整")+'</small></h3><p class="chain">'+esc(labels.join(" › ")||"暂无访问")+'</p>'+
   (issues.length?'<ul>'+issues.map(v=>'<li>'+esc(v)+'</li>').join("")+'</ul><button data-fix="'+esc(r.id)+'">调整访问顺序</button>':"")+'</section>').join("")+
  '<div class="actions"><button id="sendPrint" class="accent">'+(count?"打印含草稿标记的双卡":"打印双卡")+'</button><button id="returnDesk">返回排版台</button></div>');
 $("returnDesk").onclick=close;
 $("sendPrint").onclick=()=>{close();window.print()};
 $("modalbody").querySelectorAll("[data-fix]").forEach(b=>b.onclick=()=>{rid=b.dataset.fix;index=0;render();editVisits()});
}
function printPage(r,view,rows,pageLabel,issues){
 const {paper,mm,bind,lang}=project.layout;
 const el=document.createElement("section");
 el.className="page";el.dataset.view=view;el.style.width=(paper==="A5"?148:210)+"mm";el.style.height=(paper==="A5"?210:297)+"mm";
 el.style.setProperty("--cell",mm+"mm");
 const draft=issues.length?'<p class="draft">草稿 · '+esc(issues.slice(0,2).join("；")+(issues.length>2?"（共 "+issues.length+" 项）":""))+'</p>':"";
 el.innerHTML='<div class="slip '+bind+'"><h3>'+esc(r.name)+'</h3><p class="sub">'+esc(project.title)+'<br>1∶'+r.scale+' · IOF 2018 · '+mm+' mm<br>'+(view==="sym"?"符号卡":lang==="en"?"Text card":"文字卡")+'　'+pageLabel+'</p>'+draft+table(rows,view)+'</div><div class="ruler"></div><div class="scaleprint">50 mm　·　打印比例 100%</div>';
 return el;
}
function paginate(r,view,issues,out){
 const rows=sequence(project,r);
 if(!rows.length)return [[]];
 // Use the formatted rows themselves, including the font metrics and wrapped header.
 const measure=printPage(r,view,rows,"999 / 999",issues);
 out.append(measure);
 const heights=Array.from(measure.querySelectorAll("tbody tr"),tr=>tr.getBoundingClientRect().height);
 const meter=measure.querySelector(".ruler").getBoundingClientRect().width/50;
 const footerBottom=measure.querySelector(".scaleprint").getBoundingClientRect().bottom;
 const pageBottom=measure.getBoundingClientRect().bottom;
 const budget=heights.reduce((a,b)=>a+b,0)+(pageBottom-footerBottom)-11*meter;
 measure.remove();
 const chunks=[];let chunk=[],used=0;
 heights.forEach((height,i)=>{
  if(chunk.length && used+height>budget){chunks.push(chunk);chunk=[];used=0}
  chunk.push(rows[i]);used+=height;
 });
 chunks.push(chunk);
 return chunks;
}
function preparePrint(){
 const paper=project.layout.paper;
 let style=$("paperSize");
 if(!style){style=document.createElement("style");style.id="paperSize";document.head.append(style)}
 style.textContent="@page{size:"+(paper==="A5"?"148mm 210mm":"210mm 297mm")+";margin:0}";
 const out=$("printout");
 out.replaceChildren();out.classList.add("measuring");
 try{
  for(const r of project.routes){
   const {issues}=routeProof(project,r);
   for(const view of ["sym","txt"]){
    const chunks=paginate(r,view,issues,out);
    chunks.forEach((rows,i)=>out.append(printPage(r,view,rows,(i+1)+" / "+chunks.length,issues)));
   }
  }
 }finally{out.classList.remove("measuring")}
}
window.addEventListener("beforeprint",preparePrint);
$("print").onclick=printReview;
$("open").onclick=()=>$("file").click();$("file").onchange=e=>{importFile(e.target.files[0]);e.target.value=""};$("save").onclick=()=>{download(project.title+".flag.json",project);say("已生成工程文件，可用「打开工程」复开")};
function undo(){if(!stack.length)return;const s=stack.pop();project=JSON.parse(s.before);rid=s.rid;index=s.index;render();say("已撤销上一步")}
$("undo").onclick=undo;window.addEventListener("keydown",e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="z"&&!e.shiftKey&&!$("modal").open&&!e.target.matches("input,textarea")){e.preventDefault();undo()}});
$("sym").onclick=()=>{mode="sym";render()};$("txt").onclick=()=>{mode="txt";render()};$("history").onclick=()=>show('<h2>改动记录</h2>'+((project.log||[]).slice().reverse().map(v=>'<p class="log">'+esc(v)+'</p>').join("")||'<p>当前工程尚无改动。</p>'));$("newRoute").onclick=newRoute;$("fresh").onclick=newEvent;$("editRoute").onclick=editVisits;$("dictionary").onclick=dictionary;render();
