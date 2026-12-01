"use strict";
const $=id=>document.getElementById(id);
const narrow=matchMedia("(max-width:480px)");
let cursor=0;
const key="common-testimony/folio/v1";
let doc=Folio.validate(Folio.sample), view=0, history=[], future=[];
function say(message){$("message").textContent=message;}
function persist(){
  try {localStorage.setItem(key,JSON.stringify(doc));$("saved").textContent="本机已暂存";}
  catch {$("saved").textContent="请保存作品文件";}
}
try{
  const raw=localStorage.getItem(key);
  if(raw){doc=Folio.validate(JSON.parse(raw));$("saved").textContent="已恢复本机稿";}
  else $("saved").textContent="原创范作";
}catch{say("无法恢复本机暂存，已打开范作。");}
function change(next,notice=""){
  const checked=Folio.validate(next);
  history.push(doc);if(history.length>100)history.shift();
  doc=checked;future=[];persist();render();say(notice);
}
function undo(){
  if(!history.length)return;future.push(doc);doc=history.pop();persist();render();say("已撤销上一步。");
}
function redo(){
  if(!future.length)return;history.push(doc);doc=future.pop();persist();render();say("已重做一步。");
}
function toggle(id){
  if(view===2)return;
  const next=Folio.clone(doc), ids=next.marks[view];
  if(ids.includes(id))ids.splice(ids.indexOf(id),1);else ids.push(id);
  change(next);$("word-"+id).focus({preventScroll:true});
}
function el(tag,text){const node=document.createElement(tag);if(text!==undefined)node.textContent=text;return node;}
function render(){
  // Keep visual, reading and keyboard order aligned when the narrow view stacks.
  const readingPane=document.querySelector(".reading");
  const anchor=document.querySelector(narrow.matches?".views":".manuscript");
  if(anchor.nextElementSibling!==readingPane)anchor.after(readingPane);
  $("title").textContent=doc.title; document.title=doc.title+" · 同页异供";
  document.body.classList.toggle("mode-b",view===1);
  ["va","vb","vc"].forEach((id,i)=>$(id).setAttribute("aria-pressed",String(i===view)));
  const sets=Folio.subsets(doc), cells=Folio.positions(doc,narrow.matches?3:6);
  cursor=Math.min(cursor,cells.length-1);
  $("what").textContent=view===2?"两份遮片叠合":(view===0?"甲":"乙")+" ／ "+doc.roles[view];
  $("count").textContent=(view===2?"共有 ":"保留 ")+sets[view].length+" ／ "+cells.length+" 格";
  $("hint").textContent=view===2?"甲、乙为独选，双为共同保留。按原序读下去。":"点词格保留，再点撤回。用方向键移位，空格圈选。";
  const grid=$("grid");grid.replaceChildren();
  let row=-1, group;
  for(const {id,word,row:r} of cells){
    if(r!==row){row=r;group=el("div");group.className="wordrow";grid.append(group);}
    const a=sets[0].includes(id),b=sets[1].includes(id),both=a&&b;
    const button=el(view===2?"span":"button");
    button.id="word-"+id; button.className="word";
    let marker=String(id+1).padStart(2,"0");
    if(view===2){
      const flag=both?"双":a?"甲":b?"乙":"";
      if(flag){marker+=" "+flag;button.classList.add(both?"both":a?"only-a":"only-b");}
    }else{
      const kept=sets[view].includes(id);if(kept){button.classList.add("keep");marker+=" ✓";}
      button.setAttribute("aria-pressed",String(kept));button.setAttribute("aria-label","第 "+(id+1)+" 格 "+word);
      button.tabIndex=id===cursor?0:-1;
      button.onfocus=()=>{
        const previous=$("word-"+cursor);
        if(previous)previous.tabIndex=-1;
        cursor=id;button.tabIndex=0;
      };
      button.onclick=()=>toggle(id);
      button.onkeydown=e=>{
        const delta={ArrowLeft:-1,ArrowRight:1,ArrowUp:-6,ArrowDown:6}[e.key];
        if(delta){e.preventDefault();const dest=cells[id];
          const target=(e.key==="ArrowUp"||e.key==="ArrowDown")?cells.find(c=>c.col===dest.col&&c.row===dest.row+Math.sign(delta)):cells[id+delta];
          if(target)$("word-"+target.id).focus();}
      };
    }
    button.append(el("small",marker),el("span",word));group.append(button);
  }
  const read=$("readings");read.replaceChildren();
  $("readtype").textContent=view===2?"叠合读本":"当页台词";
  const indices=view===2?[2,0,1]:[view];
  for(const i of indices){
    const section=el("section");section.className="excerpt"+(view===2&&i!==2?" sm":"");
    const label=i===2?"共同底稿":(i===0?"甲":"乙")+" ／ "+doc.roles[i];
    const line=el("p",Folio.reading(doc,sets[i])||(i===2?"还没有共同保留的词。":"圈一格，写下第一个词。"));
    if(!sets[i].length)line.className="empty";
    section.append(el("h2",label),line);read.append(section);
  }
  $("clear").hidden=view===2;$("clear").disabled=view===2||sets[view].length===0;
  $("sendrole").disabled=$("receiverole").disabled=view===2;
  $("sendrole").textContent=view===2?"导出单人稿":"导出"+roleName(view)+"稿";
  $("receiverole").textContent=view===2?"接收伙伴稿":"接收"+roleName(1-view)+"稿";
  $("exchangeinfo").textContent=view===2?"先切回自己的圈词页，再导出或接收单人稿。":"";
  $("undo").disabled=!history.length;$("redo").disabled=!future.length;
}
["va","vb","vc"].forEach((id,i)=>$(id).onclick=()=>{view=i;render();say("");});
$("clear").onclick=()=>{
  if(view===2)return;
  const next=Folio.clone(doc);next.marks[view]=[];change(next,"已清空本版，可撤销。");
};
$("undo").onclick=undo;$("redo").onclick=redo;
$("edit").onclick=()=>{
  $("drafttitle").value=doc.title;$("roleA").value=doc.roles[0];$("roleB").value=doc.roles[1];
  $("source").value=doc.lines.map(l=>l.join(" ")).join("\n");$("error").textContent="";$("editor").showModal();
};
$("cancel").onclick=()=>$("editor").close();
$("form").onsubmit=e=>{
  e.preventDefault();
  try{
    const next=Folio.clone(doc);next.title=$("drafttitle").value;
    next.roles=[$("roleA").value,$("roleB").value];const source=$("source").value.trim();
    if(!source)throw Error("请先写下母文。");
    const lines=source.split(/\r?\n/).map(l=>l.trim().split(/\s+/));
    if(JSON.stringify(lines)!==JSON.stringify(next.lines)){next.lines=lines;next.marks=[[],[]];}
    const checked=Folio.validate(next);change(checked,"已应用母文。");$("editor").close();
  }catch(err){$("error").textContent=err.message;}
};
function download(content,ext,type){
  const url=URL.createObjectURL(new Blob([content],{type})),a=el("a");
  a.href=url;a.download=(doc.title.replace(/[\\/:*?"<>|]/g,"_")||"同页异供")+ext;
  document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),3000);
}
$("save").onclick=()=>{download(JSON.stringify(doc,null,2),"·作品.json","application/json");say("已导出可编辑的作品文件。");};
$("export").onclick=()=>{download(Folio.transcript(doc),"·对读.txt","text/plain;charset=utf-8");say("已导出母文、三个读本与词位。");};
$("load").onclick=()=>$("file").click();
async function readJSON(file){
  if(file.size>64000)throw Error("文件超过 64 KB。");
  try{return JSON.parse(await file.text());}catch{throw Error("文件中不是有效的 JSON。");}
}
$("file").onchange=async()=>{
  const f=$("file").files[0];$("file").value="";if(!f)return;
  try{
    const raw=await readJSON(f);
    if(raw?.format==="common-testimony/role/1")throw Error("单人稿请在「异地合写」中接收。");
    const next=Folio.validate(raw);change(next,"已重开作品。");
  }catch(err){say("无法打开作品："+err.message);}
};
narrow.addEventListener("change",()=>{
  const focusInGrid=$("grid").contains(document.activeElement);render();
  if(focusInGrid&&view!==2)$("word-"+cursor).focus({preventScroll:true});
});
function roleName(side){return side===0?"甲":"乙";}
function exchangeInfo(text){$("exchangeinfo").textContent=text;}
$("blank").onclick=()=>{
  download(JSON.stringify(Folio.blankCopy(doc),null,2),"·空白母文.json","application/json");
  exchangeInfo("已下载空白母文，两位作者均可用「重开作品」打开。");
};
$("sendrole").onclick=()=>{
  if(view===2)return;
  download(JSON.stringify(Folio.roleFile(doc,view),null,2),"·"+roleName(view)+"稿.json","application/json");
  exchangeInfo("已导出"+roleName(view)+"稿，内含母文和本人的圈选。");
};
$("receiverole").onclick=()=>$("rolefile").click();
let pendingMerge=null;
$("rolefile").onchange=async()=>{
  const file=$("rolefile").files[0];$("rolefile").value="";if(!file)return;
  const original=doc, reader=view;
  try{
    const raw=await readJSON(file);
    if(doc!==original||view!==reader)throw Error("工作台已变动，请重新接收文件。");
    const next=Folio.mergeRole(doc,raw,reader),side=1-reader;
    const before=doc.marks[side],after=next.marks[side];
    if(JSON.stringify(before)===JSON.stringify(after)){
      exchangeInfo(roleName(side)+"稿已与本机一致。");return;
    }
    $("mergetitle").textContent="接收"+roleName(side)+"稿 ／ "+doc.roles[side];
    $("mergeintro").textContent="题名、角色、词格和分行均一致。合入会更新"+roleName(side)+"版，可用「撤销」恢复。";
    for(const [prefix,ids] of [["before",before],["after",after]]){
      $(prefix+"words").textContent=Folio.reading(doc,ids)||"〔空〕";
      $(prefix+"ids").textContent="词位 "+(ids.map(i=>i+1).join("、")||"无");
    }
    pendingMerge={original,reader,next};$("mergebox").showModal();$("dismissmerge").focus();
  }catch(err){exchangeInfo("未合入："+err.message);}
};
$("mergebox").addEventListener("close",()=>{pendingMerge=null;});
$("dismissmerge").onclick=()=>{$("mergebox").close();exchangeInfo("已保留本机稿。");};
$("applymerge").onclick=()=>{
  if(!pendingMerge)return;
  const {original,reader,next}=pendingMerge;$("mergebox").close();
  if(doc!==original||view!==reader){exchangeInfo("工作台已变动，请重新接收文件。");return;}
  change(next);exchangeInfo("已合入"+roleName(1-reader)+"稿，可以叠合对读。");
};
function buildPrint(){ $("plates").replaceChildren(makePlates(doc)); }
window.addEventListener("beforeprint",buildPrint);
$("print").onclick=()=>{buildPrint();window.print();};
render();
