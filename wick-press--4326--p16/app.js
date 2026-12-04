"use strict";
const $=id=>document.getElementById(id);
const names=["朱砂","琥珀","松石","天青","藤紫","月白"];
const storageKey="wick-theatre/1";
const blanks=()=>["","","",""];
let log=Wick.fresh(1729), draft=blanks(), cursor=0, hintGuess="";
const modal=$("modal");
function announce(text){$("notice").textContent=text;}
function persist(){
  try {localStorage.setItem(storageKey,JSON.stringify({log,draft,cursor}));}
  catch {announce("本地存储不可用，可导出回放保留已提交的幕次。");}
}
function load(){
  try {
    const raw=localStorage.getItem(storageKey);
    if(!raw) return;
    const s=JSON.parse(raw);
    const checked=Wick.verify(s.log);
    if(!Array.isArray(s.draft)||s.draft.length!==4||s.draft.some(x=>typeof x!=="string"||!/^([1-6])?$/.test(x))||!Number.isInteger(s.cursor)||s.cursor<0||s.cursor>3)
      throw Error("草稿无效");
    log=checked;draft=s.draft;cursor=s.cursor;
    announce("已恢复本场及未提交的排珠。");
  } catch {announce("本地场记无法核验，已开启默认场次。可从备份验证回放。");}
}
function bead(d){return '<span class="bead c'+d+'" aria-label="'+names[Number(d)-1]+' '+d+'">'+d+'</span>';}
function beads(s){return '<span class="beads">'+[...s].map(bead).join("")+'</span>';}
function render(){
  const phase=Wick.phase(log),active=phase==="playing",n=log.turns.length;
  $("seed").textContent="#"+log.seed;$("rounds").textContent="已猜 "+n+" / "+Wick.limit;
  $("remaining").textContent=(log.turns.at(-1)?.remaining??1296).toLocaleString("en-US");
  $("draft-title").textContent=active?"第 "+(n+1)+" 幕 · 排珠":phase==="won"?"猜中了，谢幕！":"八幕已尽，揭晓珠序";
  $("stage-caption").textContent=active?"点选彩珠，或先点珠位回改":"幕后珠序 · 场次 #"+log.seed;
  const last=log.turns.at(-1);
  $("last-note").hidden=!last;
  if(last) $("last-note").textContent="上幕 · "+last.exact+" 同位，"+last.near+" 异位　|　剩 "+last.remaining+" 种";
  const slots=active?draft:[...Wick.secret(log.seed)];
  $("sockets").innerHTML=slots.map((d,i)=>'<button class="socket '+(active&&i===cursor?"active":"")+'" data-slot="'+i+'" '+(active?'aria-pressed="'+(i===cursor)+'"':'disabled')+' aria-label="第 '+(i+1)+' 位，'+(d?names[Number(d)-1]:"空")+'"><small>0'+(i+1)+'</small>'+(d?bead(d):'<span class="vacant">·</span>')+'</button>').join("");
  $("controls").hidden=!active;$("submit").disabled=draft.includes("");
  $("hint-box").hidden=!hintGuess;
  if(hintGuess) {
    const pool=Wick.candidates(log.turns);
    const worst=Wick.forecast(pool,hintGuess).worst;
    const purpose=pool.includes(hintGuess)?"这串也是候选答案。":"这串已排除，用来区分剩余候选。";
    $("hint-box").innerHTML='试排 '+beads(hintGuess)+'。在当前线索下，无论得到哪种反馈，最多剩 '+worst+' 种。'+purpose+'<br><button id="adopt">填入这串</button>';
    $("adopt").onclick=()=>{draft=[...hintGuess];cursor=3;hintGuess="";render();persist();};
  }
  $("log").innerHTML=n?log.turns.map((t,i)=>'<div class="entry"><span class="ordinal">'+String(i+1).padStart(2,"0")+'</span>'+beads(t.guess)+'<span class="marks" aria-label="同位 '+t.exact+'，异位 '+t.near+'"><b>'+t.exact+'</b> / '+t.near+'</span></div>').join(""):'<p class="empty">提交第一串珠序后，这里会记下同位、异位和剩余候选。</p>';
  $("replay").disabled=n===0;
}
function place(d) {
  if(Wick.phase(log)!=="playing")return;
  draft[cursor]=d;
  const next=draft.findIndex((x,i)=>!x&&i>cursor);
  cursor=next>=0?next:draft.includes("")?draft.indexOf(""):Math.min(cursor+1,3);
  hintGuess="";announce("");render();persist();
}
function erase(){if(Wick.phase(log)!=="playing")return;if(!draft[cursor]&&cursor>0)cursor--;draft[cursor]="";hintGuess="";render();persist();}
function submit(){
  if(draft.includes("")||Wick.phase(log)!=="playing")return;
  log=Wick.play(log,draft.join(""));const t=log.turns.at(-1);
  draft=blanks();cursor=0;hintGuess="";
  announce("第 "+log.turns.length+" 幕，同位 "+t.exact+"、异位 "+t.near+"，剩 "+t.remaining+" 种珠序。");
  render();persist();
}
function dialog(html){$("dialog-content").innerHTML=html;if(!modal.open)modal.showModal();}
function openReplay(archive,step,opener){
  const n=archive.turns.length;
  dialog(`
    <p class="eyebrow">VERIFIED REPLAY</p><h2>逐幕回看</h2>
    <p>场次 #${archive.seed} · 已核验 ${n} 幕</p>
    <div class="analysis-box"></div>
    <p><button id="prev">上一幕</button>
      <button id="next">下一幕</button>　<span id="replay-position"></span></p>
    <details id="try-branch"><summary>换一串会怎样？</summary>
      <p>只用截至本幕的线索，预演下一串可能收到的全部反馈。</p>
      <form id="branch-form"><label for="branch-code">试排四位珠序</label>
      <input id="branch-code" inputmode="numeric" maxlength="4" placeholder="例如 1122" autocomplete="off">
      <button type="submit">预演分支</button></form>
      <div id="branch-result" role="status"></div></details>`);
  const prev=$("prev"), next=$("next"), branch=$("try-branch");
  let pool;
  function showTurn(){
    const t=archive.turns[step-1];
    pool=Wick.candidates(archive.turns.slice(0,step));
    modal.querySelector(".analysis-box").innerHTML=`<strong>${step?"第 "+step+" 幕":"开场"}</strong>
      <p>${t?beads(t.guess)+"　同位 "+t.exact+" / 异位 "+t.near:"六色四位，允许重复。"}</p>
      <span>本幕之后剩 ${pool.length} 种</span>`;
    $("replay-position").textContent=step+" / "+n;
    prev.disabled=step===0;
    next.disabled=step===n;
    branch.hidden=t?.exact===4||step===Wick.limit;
    branch.open=false;
    $("branch-form").reset();
    $("branch-result").textContent="";
  }
  prev.onclick=()=>{
    step--;
    showTurn();
    if(prev.disabled)next.focus();
  };
  next.onclick=()=>{
    step++;
    showTurn();
    if(next.disabled)prev.focus();
  };
  showTurn();
  const initial=prev.disabled?next:prev;
  (initial.disabled?$("close"):initial).focus();
  modal.addEventListener("close",()=>opener.focus({preventScroll:true}),{once:true});
  $("branch-form").onsubmit=e=>{
    e.preventDefault();
    const guess=$("branch-code").value.trim();
    if(!/^[1-6]{4}$/.test(guess)){
      $("branch-result").textContent="请输入四位数字，每位在 1 到 6 之间。";
      return;
    }
    const {sizes,worst,expected}=Wick.forecast(pool,guess);
    const lines=sizes.map((n,i)=>n?`<tr><td>${Math.floor(i/5)} / ${i%5}</td><td><i style="width:${100*n/worst}%"></i></td><td>${n}</td></tr>`:"").join("");
    $("branch-result").innerHTML=`<p>最坏剩 <b>${worst}</b> 种；各候选等可能时平均剩 <b>${expected.toFixed(1)}</b> 种。</p><table class="branches"><thead><tr><th scope="col">同位 / 异位</th><th></th><th scope="col">候选数</th></tr></thead><tbody>${lines}</tbody></table>`;
  };
}
$("palette").innerHTML=names.map((name,i)=>'<button class="color-key" data-color="'+(i+1)+'">'+bead(String(i+1))+name+'</button>').join("");
$("palette").onclick=e=>{const b=e.target.closest("[data-color]");if(b)place(b.dataset.color);};
$("sockets").onclick=e=>{const b=e.target.closest("[data-slot]");if(b&&!b.disabled){cursor=Number(b.dataset.slot);render();persist();$("sockets").children[cursor].focus();}};
$("erase").onclick=erase;$("submit").onclick=submit;
$("hint").onclick=()=>{hintGuess=Wick.hint(Wick.candidates(log.turns));render();};
document.addEventListener("keydown",e=>{
  if(modal.open||e.ctrlKey||e.metaKey||e.altKey||Wick.phase(log)!=="playing")return;
  if(/^[1-6]$/.test(e.key)){
    e.preventDefault();place(e.key);
    if(!draft.includes(""))$("submit").focus({preventScroll:true});
  }
  else if(e.key==="Backspace"){e.preventDefault();erase();}
  else if(e.key==="Enter"&&e.target===document.body){e.preventDefault();submit();}
});
$("rules").onclick=()=>dialog('<h2>怎么玩</h2><p>排出四颗珠子后提交。同色可以多次出现。每次查询消耗一幕，八幕内四位全部猜中即胜。</p><p><b>同位</b>表示颜色和位置都对。<b>异位</b>表示颜色正确但位置不同。每颗珠只计一次，反馈不指出具体位置。</p><div class="analysis-box">若幕后为 1122，排 1111 得同位 2、异位 0；排 2211 得同位 0、异位 4。</div><p>推理提示只用过往反馈。两人输入同一场次便可各自挑战同一珠序。</p>');
$("new").onclick=()=>{
  const seed=crypto.getRandomValues(new Uint32Array(1))[0];
  dialog('<h2>开启一场推理</h2><p>相同场次会重现同一串珠序。开场后会替换本机当前场记。</p><label for="new-seed">场次编号</label><input id="new-seed" type="text" inputmode="numeric" maxlength="10" value="'+seed+'"><p id="dialog-error" role="status"></p><button class="primary" id="start">开场</button>');
  $("start").onclick=()=>{
    const value=$("new-seed").value.trim();
    if(!/^\d{1,10}$/.test(value)||Number(value)>0xffffffff){$("dialog-error").textContent="请输入 0 至 4294967295 的整数。";return;}
    log=Wick.fresh(Number(value));draft=blanks();cursor=0;hintGuess="";announce("新场已开。");render();persist();modal.close();
  };
};
$("replay").onclick=()=>{openReplay(Wick.verify(log),log.turns.length,$("replay"));};
$("export").onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(log,null,2)+"\n"],{type:"application/json"}));
  const a=document.createElement("a");a.href=url;a.download="wick-"+log.seed+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
};
$("import").onclick=()=>$("file").click();
$("file").onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  try {if(f.size>16384)throw Error("文件超过 16 KiB。");const archive=Wick.verify(JSON.parse(await f.text()));announce("已逐幕重算，回放通过核验。");openReplay(archive,0,$("import"));}
  catch(err){announce("回放验证失败，当前场次已保留。"+err.message);}
  e.target.value="";
};
load();render();
