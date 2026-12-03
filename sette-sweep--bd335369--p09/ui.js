"use strict";
const G=Scopa, $=id=>document.getElementById(id), labels=["你","马雷"];
const studies=[
  {title:"清空栈桥",goal:"在马雷出牌前赢得一次扫桌。",table:[12,23],hand:[36,1],other:[19,28],answer:36,take:[12,23],
    why:"木桨7 收走酒杯3 与宝剑4，桌面清空。这一手还有后续出牌，所以立即得到 1 次扫桌。"},
  {title:"港口的金币七",goal:"用酒杯8 收走金币七。两条等和路线只有一条含它。",table:[6,20,32,14],hand:[17,29],other:[1,22],answer:17,take:[6,20],
    why:"金币7＋宝剑1 和木桨3＋酒杯5 同为 8。前者锁定金币七的独立 1 分，还得到高权重的 7。"},
  {title:"不给对手扫桌",goal:"已知马雷有宝剑5。选一张既无法取牌、又不会让他下一手扫桌的牌。",table:[12],hand:[1,37],other:[24,19],answer:37,take:[],
    why:"留下 3＋8 后，点和为 11，一张牌最多为 10。若留下 3＋2，马雷正好用宝剑5 扫桌。"}
];
let live=G.start("PORTO-2800"), state=live, mode="play", lesson=-1, feedback="", selected=null, picks=[];
let film=null,frame=0, savedFocus=null;
function elem(tag,txt,cls){const e=document.createElement(tag);if(txt!==undefined)e.textContent=txt;if(cls)e.className=cls;return e;}
function btn(txt,fn,cls="plain"){const b=elem("button",txt,cls);b.type="button";b.onclick=fn;return b;}
function para(root,txt,cls){root.append(elem("p",txt,cls));}
function heading(root,txt){root.append(elem("h3",txt));}
function openDialog(title){
  const dialog=$("dialog");if(!dialog.open)savedFocus=document.activeElement;
  $("dlgTitle").textContent=title;$("body").replaceChildren();
  if(!dialog.open)dialog.showModal();return $("body");
}
function dismiss(){if($("dialog").open)$("dialog").close();}
$("dialog").addEventListener("close",()=>{if(savedFocus?.isConnected)savedFocus.focus();});
$("close").onclick=dismiss;
function resetSelection(){selected=null;picks=[];}
function resume(){dismiss();state=live;mode="play";feedback="";resetSelection();render();}
function loadLesson(i){
  dismiss();lesson=i;mode="lesson";feedback="";resetSelection();
  const l=studies[i];state=G.start("study-"+i);state.table=[...l.table];state.hands=[[...l.hand],[...l.other]];state.stock=[];
  const prior=Array.from({length:40},(_,c)=>c).filter(c=>![...state.table,...state.hands.flat()].includes(c));
  state.pile=[prior.filter((_,j)=>j%2===0),prior.filter((_,j)=>j%2===1)];state.last=1;render();
}
function movesText(h){return labels[h.who]+"出"+G.name(h.card)+(h.take.length?"，收 "+h.take.map(G.name).join("＋"):"，留在桌面")+(h.sweep?" · 扫桌 +1":"");}
function resultLine(){const [a,b]=G.score(state).total;return a===b?"双方平局":a>b?"你赢了这副牌":"马雷赢了这副牌";}
function render(){
  $("seed").textContent=mode==="lesson"?"STUDIO–0"+(lesson+1):state.seed;
  $("stock").textContent=state.stock.length;$("backs").replaceChildren(...state.hands[1].map(()=>elem("i")));
  $("backs").setAttribute("aria-label","马雷剩余 "+state.hands[1].length+" 张手牌");
  const active=mode!=="replay"&&!state.done&&!feedback;
  for(const [id,cards] of [["table",state.table],["hand",state.hands[0]]]){
    $(id).replaceChildren(...cards.map(c=>Art.card(c,id,id==="hand"?selected===c:picks.includes(c),!active || (id==="table"&&selected===null))));
    if(!cards.length)$(id).append(elem("span",id==="table"?"桌面已清空":"手牌已用完","empty"));
  }
  const groups=selected!==null?G.options(selected,state.table):[];
  const can=selected!==null && groups.some(set=>G.same(set,picks));
  const total=picks.reduce((v,c)=>v+G.rank(c),0);
  $("phase").textContent=mode==="replay"?"棋谱回放 · "+frame+" / "+film.moves.length:
    mode==="lesson"?"残局 "+(lesson+1)+" · "+studies[lesson].title:state.done?resultLine():"轮到你 · 第 "+(Math.floor(state.history.length/6)+1)+" 次发牌";
  $("hint").textContent=feedback || (mode==="replay"?(frame?movesText(state.history.at(-1)):"初始发牌"):
    state.done?"四十张牌已归入收牌堆。":selected===null?(mode==="lesson"?studies[lesson].goal:"先选一张手牌，再点选要收的桌牌。"):
    !groups[0].length?"无可收牌，确认将它放到桌面。":
    picks.length?"已选 "+total+" / "+G.rank(selected)+" 点"+(can?"，可以收牌。":"，可再选或点回取消。"):
    groups[0].length===1?"有同点单牌，点选其中一张。":"点选和为 "+G.rank(selected)+" 的桌牌。");
  const act=$("commit");
  act.disabled=mode==="replay"?false:(state.done||feedback?false:!can);
  act.textContent=mode==="replay"?(frame<film.moves.length?"下一手 →":"返回牌局 ↗"):feedback?"再试此题 ↻":state.done?"查看结算 ↗":selected===null?"确认出牌 →":groups[0].length?"确认收牌 →":"放到桌面 →";
  const score=$("score");score.replaceChildren();
  if(mode==="lesson"){
    para(score,studies[lesson].goal,"compact");score.append(btn("返回整局",resume,"textbtn"));$("detail").hidden=true;
  }else{
    $("detail").hidden=false;const grid=elem("div",undefined,"scoregrid");
    for(const cell of ["","你","马雷"])grid.append(elem("b",cell));
    for(const [label,arr] of [["收牌",state.pile.map(p=>p.length)],["扫桌",state.sweeps.map(p=>p.length)]])
      grid.append(elem("span",label),...arr.map(n=>elem("span",String(n),"num")));
    score.append(grid);
    if(mode==="replay"){const bar=elem("div",undefined,"replaybar");
      const back=btn("← 上一手",()=>go(frame-1));back.disabled=frame===0;bar.append(back,btn("退出回放",resume));score.append(bar);}
  }
  const log=$("history");log.replaceChildren();
  const last=state.history.slice(-3).reverse();
  if(!last.length)para(log,mode==="lesson"?"残局开始，轮到你出牌。":"开桌。各发三张，桌面四张。");
  last.forEach((h,i)=>{const p=elem("p");p.append(elem("small",String(state.history.length-i).padStart(2,"0")),document.createTextNode(movesText(h)));log.append(p);});
  if(state.done && state.history.at(-1).leftovers.length)para(log,"最后收牌者"+labels[state.last]+"另收余牌 "+state.history.at(-1).leftovers.map(G.name).join("、"));
}
function chooseCard(event){const b=event.target.closest("[data-card]");if(!b || b.disabled)return;
  const card=Number(b.dataset.card);if(b.dataset.kind==="hand"){selected=selected===card?null:card;picks=[];}
  else if(selected!==null) {picks=picks.includes(card)?picks.filter(c=>c!==card):[...picks,card];}
  render();document.querySelector('[data-kind="'+b.dataset.kind+'"][data-card="'+card+'"]')?.focus({preventScroll:true});
}
$("table").onclick=chooseCard;$("hand").onclick=chooseCard;
$("commit").onclick=()=>{
  if(mode==="replay"){if(frame<film.moves.length)go(frame+1);else resume();return;}
  if(feedback){loadLesson(lesson);return;}
  if(state.done){details();return;}
  const move=G.play(state,selected,picks);
  if(mode==="lesson"){
    const l=studies[lesson],ok=move.card===l.answer && G.same(move.take,l.take);
    if(!state.done){const ai=G.choose(G.visible(state));G.play(state,ai.card,ai.take);}
    feedback=(ok?"达成目标。":"这步未达成目标。")+l.why;
  }else if(!state.done){const ai=G.choose(G.visible(state));G.play(state,ai.card,ai.take);}
  resetSelection();render();
  if(state.done && mode==="play")details();
};
function details(){
  const root=openDialog(state.done?"本副结算 · "+resultLine():"当前收牌明细");
  const {players,points,total}=G.score(state);
  para(root,state.done?"总分　你 "+total[0]+"　／　马雷 "+total[1]:"手牌尚未用完。下表按现有收牌估算，各项在终局确定。");
  const tb=elem("table",undefined,"resulttable");
  const row=(cells,tag)=>{const tr=elem("tr");for(const c of cells)tr.append(elem(tag,c));tb.append(tr);};
  row(["项目","你","马雷"],"th");
  ["收牌数","金币数","金币七","Primiera","扫桌"].forEach((label,j)=>row([label,...players.map((p,i)=>{
    const value=[p.count,p.coins,p.seven?"有":"无",p.prime.value??"缺花色",p.sweeps][j];
    return value+"（+"+points[i][j]+"）";})],"td"));root.append(tb);
  for(const [i,p] of players.entries()){
    heading(root,labels[i]+"的四花最高权重牌");para(root,p.prime.best.map((c,j)=>c===null?G.suits[j]+"缺牌":G.name(c)+" · "+G.weights[G.rank(c)]+"点").join("　"),"compact");
    const d=elem("details");d.append(elem("summary","全部收牌与扫桌凭据"),elem("p",state.pile[i].map(G.name).join("、")||"尚无收牌","compact"),elem("p","扫桌出牌："+(state.sweeps[i].map(G.name).join("、")||"无"),"compact"));root.append(d);
  }
  if(state.done && state.history.at(-1).leftovers.length)para(root,"余牌归"+labels[state.last]+"："+state.history.at(-1).leftovers.map(G.name).join("、"),"compact");
  if(state.done)root.append(btn("逐手回看",()=>beginReplay(G.record(state)),"solid"),btn("导出棋谱",()=>download(G.record(state))));
}
$("detail").onclick=details;
$("rules").onclick=()=>{const root=openDialog("码头规则卡");[
  ["发牌","一副四十张，四种花色各 1–10。玩家先手，双方各三张，桌面四张。初桌出现至少三张 10 就重洗。双手用尽时各补三张，共六次发牌。"],
  ["选择与捕牌","每次出一张。桌上若有同点牌，必须只取其中一张；否则可任选点数和相等的一组。可取必取，无解则将手牌留在桌面。点选后再次点击可以取消。"],
  ["扫桌与收尾","取走桌面全部牌得 1 分。全副的最后一手即使扫空也不给扫桌分。余牌归上一位成功收牌的人。"],
  ["终局","收牌最多、金币最多、拥有金币七、Primiera 最高，各得 1 分。平手均不得该项分。扫桌分另加。本作打完一副便结算。"],
  ["Primiera","每花色取权重最高的一张，缺色即无资格。7＝21，6＝18，1＝16，5＝15，4＝14，3＝13，2＝12，8–10＝10。"],
  ["操作","点击或触碰手牌和桌牌，再确认。键盘可用 Tab 或 Shift＋Tab 移动，用空格或回车选择，Esc 关闭窗口。残局只练习一个决策和对手回应，返回整局可继续原来的牌。"]
  ].forEach(([a,b])=>{heading(root,a);para(root,b);});};
$("new").onclick=()=>{const root=openDialog("开一副新牌");para(root,"相同种子发出相同的牌。开始后将替换当前整局。");
 const label=elem("label","洗牌种子"),input=elem("input");input.type="text";input.maxLength=80;input.value="PORTO-"+Math.random().toString(36).slice(2,8).toUpperCase();label.append(input);root.append(label);
 const err=elem("p","","notice");root.append(btn("发牌",()=>{try{live=G.start(input.value.trim());resume();}catch(e){err.textContent=e.message;}},"solid"),err);
};
function download(rec){
  const url=URL.createObjectURL(new Blob([JSON.stringify(rec,null,2)],{type:"application/json"}));const a=elem("a");
  a.href=url;a.download="sette-sweep.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
function go(n){frame=n;state=G.replay(film,n);resetSelection();render();}
function beginReplay(rec){G.replay(rec);dismiss();mode="replay";feedback="";film=rec;go(0);}
$("files").onclick=()=>{const root=openDialog("棋谱与回放");const rec=mode==="replay"?film:G.record(live);
 para(root,"棋谱含种子、出牌与收牌组合。可从开桌逐手重放。");
 root.append(btn("回看"+(mode==="replay"?"此谱":"当前整局"),()=>beginReplay(rec),"solid"),btn("导出 JSON",()=>download(rec)));
 heading(root,"导入棋谱");const input=elem("input");input.type="file";input.accept=".json,application/json";input.setAttribute("aria-label","导入 JSON 棋谱");root.append(input);
 const err=elem("p","","notice");err.setAttribute("role","alert");root.append(err);input.onchange=async()=>{try{
   const f=input.files[0];if(!f)return;if(f.size>150000)throw Error("棋谱过大");beginReplay(JSON.parse(await f.text()));
 }catch(e){err.textContent="无法导入："+e.message;}};
};
$("brandIcon").innerHTML=Art.emblem(0);
studies.forEach((l,i)=>{const b=btn("",()=>loadLesson(i),"lessbtn");const txt=elem("div");txt.append(elem("span","0"+(i+1)),document.createTextNode(l.title));b.append(txt,document.createTextNode("↗"));$("lessons").append(b);});
render();

if(location.hash.startsWith("#replay=")){
  try{if(location.hash.length>15000)throw Error("棋谱过大");beginReplay(JSON.parse(decodeURIComponent(location.hash.slice(8))));}
  catch(e){para(openDialog("无法打开回放"),e.message);}
}
