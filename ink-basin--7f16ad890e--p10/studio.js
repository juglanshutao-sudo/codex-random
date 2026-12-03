"use strict";
const $ = id => document.getElementById(id);
const art=$("art"), guide=$("guide");
const localKey="ink-basin.worksheet.v1";
const copy = obj => JSON.parse(JSON.stringify(obj));
let recipe=Ink.parseRecipe(TIDE), cursor=recipe.steps.length;
let tool="drop", ink=Ink.PALETTE[0][1], pen={x:450,y:300}, anchor=null, pointer=null;
let revision=0, exporting=false, before=[], after=[];
const status=(message,error=false)=>{$("status").textContent=message;$("status").className=error?"error":"";};
function frame(){return new Promise(resolve=>requestAnimationFrame(resolve));}
function persist() {
  try {localStorage.setItem(localKey,JSON.stringify({recipe,cursor}));$("stored").textContent="本机草稿已存";}
  catch {$("stored").textContent="本机草稿未存，请下载工序";}
}
function snapshot(){return {recipe:copy(recipe), cursor};}
function checkpoint(){before.push(snapshot());if(before.length>40)before.shift();after=[];}
function restore(state){recipe=Ink.parseRecipe(state.recipe);cursor=Math.max(0,Math.min(recipe.steps.length,Number.isInteger(state.cursor)?state.cursor:recipe.steps.length));}
async function paint() {
  const job=++revision, ctx=art.getContext("2d"), w=art.width,h=art.height;
  art.dataset.ready="false";
  const pixels=ctx.createImageData(w,h), ops=recipe.steps.slice(0,cursor).map(Ink.prepare);
  $("busy").textContent="显纹中…";
  for(let y=0;y<h;y+=48){
    if(job!==revision)return;
    Ink.renderRows(ops,w,h,pixels.data,y,Math.min(y+48,h));
    if(y%96===0)await frame();
  }
  if(job!==revision)return;
  ctx.putImageData(pixels,0,0);$("busy").textContent="";art.dataset.ready="true";
}
function update() {
  $("title").value=recipe.title;$("stage").max=recipe.steps.length;$("stage").value=cursor;
  $("stage").disabled=recipe.steps.length===0;$("stepCount").value=cursor+" / "+recipe.steps.length;
  $("saveScope").textContent="全部 "+recipe.steps.length+" 步 · 可续作";
  $("printScope").textContent="当前第 "+cursor+" 步 · 图像";
  $("position").textContent=(cursor<recipe.steps.length?"回看":"末步")+" · 第 "+cursor+" / "+recipe.steps.length+" 步";
  $("position").classList.toggle("history",cursor<recipe.steps.length);
  $("edit").disabled=cursor===0;$("end").disabled=cursor===recipe.steps.length;
  $("undo").disabled=!before.length;$("redo").disabled=!after.length;
  $("hint").textContent=cursor<recipe.steps.length?"正在回看第 "+cursor+" 步。新手势将插在这一步之后。":tool==="drop"?"在水盘上轻点一次，落下一滴墨。":"按住水盘并拖动，松手时整排梳齿沿笔势移墨。";
  persist();paint();
}
function insert(step) {
  if(recipe.steps.length>=120){status("这张版样已满 120 步，可删除旧工序后继续。",true);return;}
  checkpoint();recipe.steps.splice(cursor,0,step);cursor++;
  status("已加入第 "+cursor+" 步 · "+(step.type==="drop"?"落墨":"拖梳"));update();
}
function goTo(n) {cancelGesture();cursor=n;update();}
function cancelGesture(){anchor=null;pointer=null;guide.replaceChildren();}
function setTool(t){
  cancelGesture();tool=t;$("drop").setAttribute("aria-pressed",String(t==="drop"));$("comb").setAttribute("aria-pressed",String(t==="comb"));
  $("dropSettings").hidden=t!=="drop";$("combSettings").hidden=t!=="comb";
  $("hint").textContent=cursor<recipe.steps.length?"新手势将插在当前步骤之后。":t==="drop"?"在水盘上轻点一次，落下一滴墨。":"按住水盘并拖动，松手时整排梳齿沿笔势移墨。";
}
function chooseInk(value){
  ink=value;const p=Ink.PALETTE.find(c=>c[1]===ink);
  $("inkName").textContent=p[0];for(const el of $("colors").children)el.setAttribute("aria-pressed",String(el.dataset.color===ink));
}
for(const [name,color] of Ink.PALETTE){
  const b=document.createElement("button");b.type="button";b.dataset.color=color;b.setAttribute("aria-label",name);b.title=name;b.style.setProperty("--color",color);b.onclick=()=>chooseInk(color);$("colors").append(b);
}
chooseInk(ink);
$("drop").onclick=()=>setTool("drop");$("comb").onclick=()=>setTool("comb");
function ranges(){$("rval").value=$("radius").value+" u";$("pval").value=$("pitch").value+" u";}
$("radius").oninput=ranges;$("pitch").oninput=ranges;ranges();
function xy(e){
  const b=art.getBoundingClientRect();
  return {x:Math.round(Math.max(0,Math.min(900,(e.clientX-b.left)*900/b.width))),y:Math.round(Math.max(0,Math.min(600,(e.clientY-b.top)*600/b.height)))};
}
function mark(tag,attrs){
  const element=document.createElementNS("http://www.w3.org/2000/svg",tag);
  for(const [k,v] of Object.entries(attrs))element.setAttribute(k,v);guide.append(element);
}
function overlay() {
  guide.replaceChildren();
  const {x,y}=pen, r=tool==="drop"?+$("radius").value:9;
  for(const [color,width] of [["#fff7dc",3.5],["#233d35",1.3]]){
    mark("circle",{cx:x,cy:y,r,fill:"none",stroke:color,"stroke-width":width});
    if(anchor && tool==="comb"){
      const dx=x-anchor.x,dy=y-anchor.y,len=Math.hypot(dx,dy)||1;
      const count=+$("teeth").value,pitch=+$("pitch").value;
      for(let k=-(count-1)/2;k<=(count-1)/2;k++){
        const ox=-dy/len*k*pitch,oy=dx/len*k*pitch;
        mark("line",{x1:anchor.x+ox,y1:anchor.y+oy,x2:x+ox,y2:y+oy,stroke:color,"stroke-width":width,"stroke-dasharray":"7 6"});
      }
    }
  }
}
function commitGesture(p) {
  if(tool==="drop")insert({type:"drop",...p,radius:+$("radius").value,color:ink});
  else if(anchor && Math.hypot(p.x-anchor.x,p.y-anchor.y)>=4)
    insert({type:"comb",...anchor,endX:p.x,endY:p.y,teeth:+$("teeth").value,pitch:+$("pitch").value});
  else status("拖梳需要两个不同的位置。",true);
  cancelGesture();
}
// Pointer Events process the art gesture. Prevent the synthetic touch click
// from consuming the next tap on a button after a drag ends.
art.addEventListener("touchstart", e=>e.preventDefault(), {passive:false});
art.onpointerdown=e=>{
  if(!e.isPrimary||e.button!==0)return;
  pen=xy(e);pointer=e.pointerId;anchor={...pen};art.setPointerCapture(e.pointerId);overlay();
};
art.onpointermove=e=>{if(!e.isPrimary || (pointer!==null && e.pointerId!==pointer))return;pen=xy(e);overlay();};
art.onpointerup=e=>{if(e.pointerId!==pointer)return;pen=xy(e);commitGesture(pen);};
art.onpointercancel=cancelGesture;
art.onpointerleave=()=>{if(!anchor)guide.replaceChildren();};
art.onblur=cancelGesture;
art.onkeydown=e=>{
  const moves={ArrowUp:[0,-1],ArrowDown:[0,1],ArrowLeft:[-1,0],ArrowRight:[1,0]};
  if(moves[e.key]){e.preventDefault();const [dx,dy]=moves[e.key],step=e.shiftKey?35:8;pen={x:Math.min(900,Math.max(0,pen.x+dx*step)),y:Math.min(600,Math.max(0,pen.y+dy*step))};overlay();}
  else if(e.key==="Enter"||e.key===" "){e.preventDefault();if(tool==="comb"&&!anchor){anchor={...pen};overlay();status("已定起点，用方向键移动，再按 Enter 收梳。");}else commitGesture(pen);}
  else if(e.key==="Escape")cancelGesture();
};
art.addEventListener("focus",()=>{if(art.matches(":focus-visible"))overlay();});
$("stage").oninput=e=>goTo(+e.target.value);$("end").onclick=()=>goTo(recipe.steps.length);
function history(from,to){
  if(!from.length)return;to.push(snapshot());restore(from.pop());cancelGesture();status("已恢复版样《"+recipe.title+"》");update();
}
$("undo").onclick=()=>history(before,after);$("redo").onclick=()=>history(after,before);
function replaceWith(value,message){
  const next=Ink.parseRecipe(value);checkpoint();recipe=next;cursor=next.steps.length;cancelGesture();status(message);update();
}
$("blank").onclick=()=>replaceWith({format:"ink-basin",version:1,title:"未题版样",steps:[]},"空盘已备好，可用撤销找回上一张。");
$("sample").onclick=()=>replaceWith(TIDE,"已载入原创版样《潮眼》。");
$("title").onchange=()=>{
  const t=$("title").value.trim();if(!t){$("title").value=recipe.title;status("版样名称不能为空。",true);return;}
  if(t!==recipe.title){checkpoint();recipe.title=t;status("已修改版样名称。");update();}
};
$("title").onkeydown=e=>{if(e.key==="Enter"&&!e.isComposing){e.preventDefault();$("title").blur();}};
$("load").onclick=()=>$("file").click();
$("file").onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{if(file.size>150000)throw Error("文件超过 150 KB");replaceWith(JSON.parse(await file.text()),"已打开工序文件，可继续编辑。");}
  catch(err){status("打开失败 · "+(err instanceof SyntaxError?"JSON 无法解析":err.message),true);}
  e.target.value="";
};
function download(blob,suffix,title){
  const a=document.createElement("a"),url=URL.createObjectURL(blob);a.href=url;a.download=(title.replace(/[\\/:*?"<>|]/g,"_")||"版样")+suffix;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
$("save").onclick=()=>{download(new Blob([JSON.stringify(recipe,null,2)+"\n"],{type:"application/json"}),".ink.json",recipe.title);status("已导出全部 "+recipe.steps.length+" 道工序。");};
$("print").onclick=async()=>{
  if(exporting)return;exporting=true;$("print").disabled=true;
  const printCursor=cursor, title=recipe.title,ops=recipe.steps.slice(0,printCursor).map(Ink.prepare);
  try{
    const canvas=document.createElement("canvas");canvas.width=1350;canvas.height=900;
    const ctx=canvas.getContext("2d"), img=ctx.createImageData(canvas.width,canvas.height);
    for(let y=0;y<canvas.height;y+=24){
      status("四点精拓第 "+printCursor+" 步 · "+Math.round(y/canvas.height*100)+"%");await frame();
      Ink.renderRows(ops,canvas.width,canvas.height,img.data,y,Math.min(y+24,canvas.height),2);
    }
    ctx.putImageData(img,0,0);const blob=await new Promise(resolve=>canvas.toBlob(resolve,"image/png"));
    if(!blob)throw Error("PNG 编码失败");download(blob,"-"+printCursor+".png",title);status("已拓印第 "+printCursor+" 步 · 1350 × 900 PNG。");
  }catch(err){status("拓印失败 · "+err.message,true);}
  finally{exporting=false;$("print").disabled=false;}
};
function addField(labelText,id,type,value,options={}){
  const label=document.createElement("label");label.textContent=labelText;
  const input=document.createElement(type==="select"?"select":"input");input.id=id;
  if(type==="select"){for(const n of options.values){const o=document.createElement("option");o.value=n;o.textContent=n;input.append(o);}}
  else {input.type=type;Object.assign(input,options);}
  input.value=value;label.append(input);$("fields").append(label);
}
$("edit").onclick=()=>{
  if(!cursor)return;const step=recipe.steps[cursor-1];$("fields").replaceChildren();
  $("dialogTitle").textContent="第 "+cursor+" 步 · "+(step.type==="drop"?"落墨":"拖梳");
  const p=document.createElement("p");p.className="coordinates";p.textContent="("+step.x+", "+step.y+")"+(step.type==="comb"?" → ("+step.endX+", "+step.endY+")":"");$("fields").append(p);
  if(step.type==="drop"){addField("墨色","editColor","color",step.color);addField("墨滴半径","editRadius","number",step.radius,{min:6,max:230,required:true,step:"any"});}
  else {addField("梳齿数","editTeeth","select",step.teeth,{values:[1,3,5,7,9]});addField("梳齿间距","editPitch","number",step.pitch,{min:16,max:150,required:true,step:"any"});}
  $("earlier").disabled=cursor<2;$("later").disabled=cursor>=recipe.steps.length;$("inspect").showModal();
};
$("closeEdit").onclick=()=>$("inspect").close();
$("editForm").onsubmit=e=>{
  e.preventDefault();
  if(!$("inspect").querySelector("form").reportValidity())return;const step=recipe.steps[cursor-1];checkpoint();
  if(step.type==="drop"){step.radius=+$("editRadius").value;step.color=$("editColor").value;}
  else {step.pitch=+$("editPitch").value;step.teeth=+$("editTeeth").value;}
  $("inspect").close();status("已更新第 "+cursor+" 步。");update();
};
function shiftStep(offset){
  const from=cursor-1, to=from+offset;if(to<0||to>=recipe.steps.length)return;
  checkpoint();const [s]=recipe.steps.splice(from,1);recipe.steps.splice(to,0,s);cursor=to+1;$("inspect").close();status("工序已移至第 "+cursor+" 步。");update();
}
$("earlier").onclick=()=>shiftStep(-1);$("later").onclick=()=>shiftStep(1);
$("remove").onclick=()=>{checkpoint();recipe.steps.splice(cursor-1,1);cursor--;$("inspect").close();status("已删除一道工序，可撤销。");update();};
try{
  const raw=localStorage.getItem(localKey);
  if(raw){restore(JSON.parse(raw));status("已续开上次的版样。");}
  else status("当前为原创版样《潮眼》，可直接续作。");
}catch{status("本机工序未能读取，已打开示范版样。",true);}
update();
