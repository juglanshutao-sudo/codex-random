"use strict";
const R=Salt, $=s=>document.querySelector(s), format="salt-cairn/1", key="salt-cairn.shift.v1";
const fresh=(seed="FIELD-06")=>({format,seed,actions:[]});
const faceMap=["","4","08","048","0268","02468","023568"];
const label=(n)=>String(n).padStart(2,"0");
const recipeText=recipe=>recipe.map((n,p)=>n?R.names[p]+" "+n:"").filter(Boolean).join(" ＋ ");
let book=fresh(), selection=0, draining=false, stored=true, corrupt=false, pane="", message="", lastPlate=0;
try {
  const raw=localStorage.getItem(key);
  if(raw){const saved=JSON.parse(raw);R.replay(saved);book=saved;}
} catch(e){stored=false;corrupt=true;}
let sch=R.schedule(book.seed), state=R.replay(book);
let replayStep=0, archiveFile=null;
function persist(){
  try{localStorage.setItem(key,JSON.stringify(book));stored=true;corrupt=false;}catch(e){stored=false;}
}
function describe(a,before){
  if(!a) return "班次开工。选一颗盐骰，再点要注入的盐池。";
  if(a[0]==="place")return "将 "+sch.rolls[before.turn-1][a[1]]+" 格"+R.names[a[2]]+"注入池中。";
  if(a[0]==="drain")return "排空"+R.names[a[1]]+"池，释放 "+R.total(before.pools[a[1]])+" 格。";
  if(a[0]==="ship")return sch.manifests[R.boat(before)].name+"收到"+(a[1]?"拼配单":"单盐单")+"，记 "+(sch.manifests[R.boat(before)].orders[a[1]].reward+(before.turn%2?2:0))+" 分。";
  const loss=before.pools.flat().filter(l=>l.until===before.turn).reduce((n,l)=>n+l.n,0);
  return (before.turn===8?"末班船离港，班次结束。":"第 "+(before.turn+1)+" 潮入港。")+(loss?"本次蒸发 "+loss+" 格。":"");
}
function recalc(){sch=R.schedule(book.seed);state=R.replay(book);selection=[0,1,2].find(i=>!state.used.includes(i))??0;draining=false;}
function lastMessage(){
  const acts=book.actions;
  if(!acts.length)return describe(null);
  return describe(acts.at(-1),R.replay({...book,actions:acts.slice(0,-1)}));
}
function act(a){
  const before=state;
  try{
    state=R.apply(state,sch,a);
    book={...book,actions:[...book.actions,a]};
    message=describe(a,before);persist();draining=false;
    if(a[0]==="place"||a[0]==="tide")selection=[0,1,2].find(i=>!state.used.includes(i))??0;
    render();if(state.done) receipt();
  }catch(e){message=e.message;render();}
}
function reset(seed){
  const next=fresh(seed.trim());R.replay(next);
  book=next;recalc();persist();message="新班次已开工。";closeDialog();render();window.scrollTo(0,0);
}
function openDialog(title,html,type){
  pane=type;$("#dialogTitle").textContent=title;$("#dialogContent").innerHTML=html;
  if(!$("#dialog").open) $("#dialog").showModal();
}
function closeDialog(){if($("#dialog").open)$("#dialog").close();pane="";}
$("#dialog").addEventListener("close",()=>pane="");
$("#close").onclick=closeDialog;
$("#dialog").addEventListener("click",e=>{if(e.target===$("#dialog")){const b=e.target.getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)closeDialog();}});
function render(){
  const focus=document.activeElement?.dataset;
  const refocus=focus?.die!==undefined?'[data-die="'+focus.die+'"]':focus?.pool!==undefined?'[data-pool="'+focus.pool+'"]':null;
  const s=state,i=R.boat(s),left=2-s.jobs,roll=sch.rolls[s.turn-1], manifest=sch.manifests[i];
  const departure = s.done ? '已交班' : '第 '+label(i*2+2)+' 潮末离港';
  $("#bar").innerHTML='<div class="stat"><small>潮次</small><b>'+label(s.turn)+'</b><em>/ 08</em><small class="mobile-depart">'+departure+'</small></div><div class="progress" aria-hidden="true">'+Array.from({length:8},(_,j)=>'<i class="'+(j===s.turn-1?'now':j<s.turn?'past':'')+'"></i>').join("")+'<small>'+ departure+'</small></div><div class="stat right"><small>工分</small><b>'+s.score+'</b></div><div class="stat right"><small>已交</small><b>'+s.delivered.filter(Boolean).length+'</b><em>/ 8</em></div>';
  $("#jobs").innerHTML='<div class="jobs-count"><strong>余 '+(s.done?0:left)+' 工位</strong><i class="'+(left>0&&!s.done?"":"spent")+'"></i><i class="'+(left>1&&!s.done?"":"spent")+'"></i></div>';
  $("#dice").innerHTML=roll.map((v,j)=>{
    const used=s.used.includes(j), disabled=s.done||!left||used;
    const pips=Array.from({length:9},(_,k)=>'<i class="'+(faceMap[v].includes(String(k))?"on":"")+'"></i>').join("");
    return '<button class="die '+(used?"spent":"")+'" data-die="'+j+'" aria-label="盐骰 '+(j+1)+'，'+v+' 点" aria-pressed="'+(!disabled&&!draining&&selection===j)+'" '+(disabled?'disabled':'')+'><span aria-hidden="true" class="face">'+pips+'</span><span><small>DIE '+label(j+1)+'</small><b>'+v+' 点'+(used?" · 用":"")+'</b></span></button>';
  }).join("");
  $("#guide").textContent=s.done?"班次结束，可查看结算或重开。":!left?"工位已用完。配齐后仍可点「装船」，或结束本潮。":draining?"点一个有盐的池排空整池，占用 1 工位。":"已选 "+roll[selection]+" 点，点盐池注入。配齐后点「装船」，不占工位。";
  $("#drain").disabled=s.done||!left||!s.pools.some(p=>p.length);
  $("#drain").setAttribute("aria-pressed",draining);$("#drain").textContent=draining?"取消排空":"排空盐池";
  $("#pools").innerHTML=s.pools.map((lots,p)=>{
    const sum=R.total(lots), until=lots.length?Math.min(...lots.map(l=>l.until)):null;
    const loss=lots.filter(l=>l.until===until).reduce((a,l)=>a+l.n,0);
    const full=sum+roll[selection]>R.CAP, blocked=s.done||!left||(draining?!sum:full);
    const age=until===null?"保盐 "+R.life[p]+" 潮":(until===s.turn?"本潮末":("第 "+until+" 潮末"))+" 蒸发 "+loss;
    const check=draining?null:R.preview(s,sch,selection,p);
    const orderIds=ids=>ids.map(j=>String.fromCharCode(65+i)+(j+1)).join("、");
    const changes=check?[
      check.gains.length ? "可交 "+orderIds(check.gains) : "",
      check.losses.length ? "失配 "+orderIds(check.losses) : ""
    ].filter(Boolean).join(" · "):"";
    const projection=check?(check.full?"此骰超量":"注后 "+check.volume+(changes?" · "+changes:"")):"";
    return '<button class="pan" data-pool="'+p+'" '+(blocked?'disabled':'')+' aria-label="'+R.names[p]+'池，库存 '+sum+'，'+age+'，'+projection+'"><i class="rake" aria-hidden="true"></i><span class="pan-head"><strong>'+R.names[p]+'</strong><small>PAN '+label(p+1)+'</small></span><span class="level">'+label(sum)+' <small>/ 12</small></span><span class="age">'+age+'</span>'+(projection?'<span class="projection '+(changes?(check.losses.length?'loss':'gain'):'')+'">'+projection+'</span>':'')+'</button>';
  }).join("");
  $("#boat-tag").textContent=manifest.name+" · "+label(i*2+2)+" 潮离港";
  $("#orders").innerHTML=manifest.orders.map((o,j)=>{
    const sent=s.delivered[i*2+j],ok=R.canShip(s,sch,j);
    const pieces=o.recipe.map((n,p)=>n?'<b class="salt-'+p+'"><i></i>'+R.names[p]+' <em>'+n+'</em></b>':"").filter(Boolean).join('<span>＋</span>');
    const diff=o.recipe.map((n,p)=>{if(!n)return "";const d=n-R.total(s.pools[p]);return !d?"":R.names[p]+(d>0?"缺 ":"多 ")+Math.abs(d);}).filter(Boolean).join(" · ");
    return '<article class="ticket '+(j?"blend ":"")+(sent?"sent":ok?"ready":"")+'"><div class="ticket-top"><strong><small>'+String.fromCharCode(65+i)+String(j+1)+'</small>　'+(j?"拼配单":"单盐单")+'</strong><span class="ticket-amount">+'+o.reward+' <small>分</small></span></div><div class="recipe">'+pieces+'</div><div class="ticket-tail"><small>'+(sent?"货物已离港":ok?"整池精确匹配":s.done?"班次结束":diff)+'</small><button data-ship="'+j+'" '+(ok?"":"disabled")+'>'+(sent?"✓ 已交":ok?("装船"+(s.turn%2?" · 奖 2":"")+" ↗"):"待配齐")+'</button></div></article>';
  }).join("");
  $("#forecast").disabled=i===3;$("#forecast").textContent=i===3?"末班船已靠港":"预览下一班船单 ↗";
  $("#end").disabled=s.done;$("#end").textContent=s.done?"已交班":s.turn===8?"结束值班 →":"结束本潮 →";
  $("#undo").disabled=!book.actions.length;$("#feedback").textContent=message||lastMessage();
  $("#seedText").textContent="SEED / "+book.seed;
  $("#saveState").textContent=corrupt?"原存档无法读取 · 可导入记录":stored?"● 本机自动存档":"本机存档不可用 · 请导出";
  $("#plate").textContent="TIDE PLATE / "+label(s.turn);
  $("#summary").hidden=!s.done;if(s.done)$("#summary").innerHTML='<button class="action" data-ui="receipt">打开交班结算</button>';
  if(lastPlate!==s.turn){lastPlate=s.turn;drawCoast(s.turn);}
  if(refocus)document.querySelector(refocus+':enabled')?.focus({preventScroll:true});
}
function chooseDie(i){if(state.done||state.jobs>=2||state.used.includes(i))return;selection=i;draining=false;render();}
function choosePool(p){
  if($('[data-pool="'+p+'"]').disabled)return;
  act(draining?["drain",p]:["place",selection,p]);
}
function undo(){
  if(!book.actions.length)return;
  book={...book,actions:book.actions.slice(0,-1)};recalc();persist();message="已撤回上一步。";render();
}
function endTide(){
  if(state.done)return;
  const ready=[0,1].some(j=>R.canShip(state,sch,j)),left=2-state.jobs;
  if(ready||left||state.turn===8){
    openDialog(state.turn===8?"末班船即将离港":"结束第 "+state.turn+" 潮？",'<p>'+[left?'尚有 '+left+' 个工位可用。':'',ready?'还有可立即装船的货单。':'',state.turn%2===0?'离港后，本船未交的货单将到期。':'船单会保留到下一潮。'].join("")+'</p><div class="row"><button class="action" data-ui="close">返回盐场</button><button class="primary" data-ui="advance">确定结束</button></div>',"confirm");
  }else act(["tide"]);
}
function rules(){
  openDialog("值班手册",'<ol><li>每班八潮。每潮掷三骰，可选两颗，每颗的全部点数注入一个盐池。也可花一工位排空整池。</li><li>雪盐、胭盐、青盐分别保留 2、3、4 潮（含注入的这一潮），逐批在指定潮末蒸发。每池最多 12 格。</li><li>船只每两潮换班。指定盐池须各自精确等于配方；未列的盐池可留存。装船清空配方所列盐池，不耗工位。</li><li>每单工分见船单，靠港首潮提前交货另奖 2 分。每份船单限交一次，末潮结束后按总分结算。</li></ol><p class="compact"><b>键盘</b>　1 / 2 / 3 选骰，A / S / D 选池，E 结束本潮。所有工具也可用 Tab、Enter 操作，Esc 关闭弹窗。</p>',"rules");
}
function forecast(){
  const i=R.boat(state)+1;if(i>3)return;
  const m=sch.manifests[i];openDialog("下一班 · "+m.name,"<p>第 "+(2*i+1)+" 潮靠港，第 "+(2*i+2)+" 潮末离港。</p>"+m.orders.map((o,j)=>'<div class="entry"><b>'+(j?"拼配单":"单盐单")+'</b>　'+recipeText(o.recipe)+'　（'+o.reward+' 分）</div>').join(""),"forecast");
}
function receipt(){
  const s=state,shipCount=s.delivered.filter(Boolean).length;
  openDialog("交班结算",'<div class="recap"><p>盐务簿 · 完成八潮</p><strong>'+s.score+' 工分</strong><p>交付 '+shipCount+' / 8 单　·　蒸发 '+s.expired+' 格　·　排空 '+s.drained+' 格</p></div>'+sch.manifests.map((m,i)=>'<p>'+m.name+'　'+m.orders.map((o,j)=>s.delivered[i*2+j]?'✓ '+(j?"拼配":"单盐"):'— '+(j?"拼配":"单盐")).join("　")+'</p>').join("")+'<div class="row"><button class="action" data-ui="playback">逐步回放</button><button class="action" data-ui="download">导出记录</button><button class="primary" data-ui="repeat">同种再开</button></div>',"receipt");
}
function archive(){
  archiveFile=null;
  openDialog("班次档案",'<p>种子决定八潮骰面和船单。同种重玩可比较不同的调度方案。</p><label>班次种子<input id="newSeed" maxlength="48" autocomplete="off"></label><div class="row"><button class="action" data-ui="random">抽新种子</button><button class="primary" data-ui="restart">开始此班次</button></div><div class="compact"><p>当前班次记录了 '+book.actions.length+' 步。导出文件可在另一台设备载入并继续值班。</p><div class="row"><button class="action" data-ui="playback">逐步回放</button><button class="action" data-ui="download">导出记录</button><label class="file-pick">导入记录<input id="importer" type="file" accept=".json,application/json"></label></div><p id="archiveMsg" role="status"></p></div>',"archive");
  $("#newSeed").value=book.seed;
  $("#importer").onchange=async(e)=>{
    const f=e.target.files[0];if(!f)return;
    try{
      if(f.size>16000)throw Error("文件超过 16 KB");
      const candidate=JSON.parse(await f.text());R.replay(candidate);
      archiveFile={format,seed:candidate.seed,actions:candidate.actions};
      openDialog("载入班次记录？",'<p id="importInfo"></p><div class="row"><button class="action" data-ui="archive">取消</button><button class="primary" data-ui="confirmImport">替换本机班次</button></div>',"import");
      $("#importInfo").textContent="种子 "+archiveFile.seed+"，共 "+archiveFile.actions.length+" 步。载入后将替换当前记录。";
    }catch(err){$("#archiveMsg").textContent="导入失败。"+err.message;}
  };
}
function download(){
  const blob=new Blob([JSON.stringify(book,null,2)+"\n"],{type:"application/json"}),url=URL.createObjectURL(blob),a=document.createElement("a");
  a.href=url;a.download="salt-cairn-shift.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function playback(n){
  replayStep=Math.max(0,Math.min(book.actions.length,n));
  const slice=book.actions.slice(0,replayStep),s=R.replay({...book,actions:slice}), line=describe(slice.at(-1),R.replay({...book,actions:slice.slice(0,-1)}));
  openDialog("逐步回放",'<p>第 '+replayStep+' / '+book.actions.length+' 步　·　第 '+s.turn+' 潮　·　'+s.score+' 工分</p><div class="entry">'+line+'</div><p>'+s.pools.map((p,i)=>R.names[i]+' '+R.total(p)).join("　")+'</p><div class="row"><button class="action" data-ui="prev" '+(replayStep?"":"disabled")+'>← 上一步</button><button class="action" data-ui="next" '+(replayStep<book.actions.length?"":"disabled")+'>下一步 →</button><button class="action" data-ui="archive">返回档案</button></div>',"playback");
}
function confirmRestart(seed){
  if(!seed.trim()){const msg=$("#archiveMsg");if(msg)msg.textContent="请输入班次种子。";return;}
  if(!book.actions.length||state.done){reset(seed);return;}
  openDialog("开始新班次？",'<p>当前班次将被替换。可以先导出记录。</p><div class="row"><button class="action" data-ui="download">导出本班</button><button class="action" data-ui="archive">返回档案</button><button class="primary" id="confirmedReset">确定重开</button></div>',"restart");$("#confirmedReset").onclick=()=>reset(seed);
}
const buttons={help:rules,archive,drain:()=>{draining=!draining;render();},undo,end:endTide,forecast};
for(const [id,fn] of Object.entries(buttons))$("#"+id).onclick=fn;
const actions={
  close:closeDialog,advance:()=>{closeDialog();act(["tide"]);},receipt,archive,playback:()=>playback(0),prev:()=>playback(replayStep-1),next:()=>playback(replayStep+1),
  download,repeat:()=>confirmRestart(book.seed),restart:()=>confirmRestart($("#newSeed").value),
  random:()=>{$("#newSeed").value="SALT-"+crypto.getRandomValues(new Uint32Array(1))[0].toString(36).toUpperCase();},
  confirmImport:()=>{if(!archiveFile)return;book=archiveFile;archiveFile=null;recalc();persist();closeDialog();message="班次已载入，可回放或继续操作。";render();}
};
document.addEventListener("click",e=>{
  const b=e.target.closest("button");if(!b||b.disabled)return;
  if(b.dataset.ui)actions[b.dataset.ui]?.();
  else if(b.dataset.die!==undefined)chooseDie(+b.dataset.die);
  else if(b.dataset.pool!==undefined)choosePool(+b.dataset.pool);
  else if(b.dataset.ship!==undefined)act(["ship",+b.dataset.ship]);
});
document.addEventListener("keydown",e=>{
  if(e.ctrlKey||e.altKey||e.metaKey||e.repeat||e.isComposing||$("#dialog").open||["INPUT","TEXTAREA"].includes(e.target.tagName))return;
  const k=e.key.toLowerCase();if("123".includes(k)&&k.length===1){e.preventDefault();chooseDie(Number(k)-1);}
  else if(["a","s","d"].includes(k)){e.preventDefault();choosePool("asd".indexOf(k));}
  else if(k==="e"){e.preventDefault();endTide();}
});
recalc();render();
new ResizeObserver(()=>drawCoast(state.turn)).observe($("#coast"));
