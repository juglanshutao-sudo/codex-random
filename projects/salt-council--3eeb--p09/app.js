"use strict";
const G=SaltGame, $=id=>document.getElementById(id), key="salt-council.v1";
const empty=()=>[0,0,0,0];
const fresh=seed=>({seed,history:[],draft:empty(),stage:"plan"});
let game=fresh("白鹭湾"), storageMessage="", forecast=0, reviewTurn=0, noticeTimer;
const dialog=$("dialog");
try {
  const saved=localStorage.getItem(key);
  if(saved) game=G.decode(JSON.parse(saved));
} catch {storageMessage="浏览器中的潮册无法读取。你仍可用文件导入或导出进度。";}
function save(){
  try{localStorage.setItem(key,JSON.stringify(snapshot()));storageMessage="";}catch{storageMessage="浏览器未允许本地保存。请导出潮册文件以保留进度。";}
}
function snapshot(){return G.encode(game.seed,game.history,game.draft,game.stage);}
function msg(s){
  $("notice").textContent=s;
  const feedback=$("modalFeedback"); if(feedback)feedback.textContent=s;
  clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>{$("notice").textContent="";},3200);
}
const turn=()=>game.stage==="reveal"?game.history.length-1:game.history.length;
const remaining=()=>8-game.draft.reduce((a,b)=>a+b,0);
const esc=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const nn=i=>String(i).padStart(2,"0");
const btn=(label,attributes="",style="soft")=>'<button class="'+style+'" '+attributes+'>'+label+'</button>';
const disabled=flag=>flag?" disabled":"";
const winnerText=d=>d.winners.length===0?"无人":d.winners.length>1?"并列":G.houses[d.winners[0]];
const nameCell=i=>'<span class="fieldname"><i class="code">'+G.codes[i]+'</i>'+G.fields[i]+'</span>';
function focusAfter(action){
  const id=document.activeElement?.id;
  action();save();render();
  if(id){const el=$(id);if(el&&!el.disabled)el.focus({preventScroll:true});}
}
function renderStandings(){
  const scores=G.totals(game.history);
  $("standings").innerHTML=scores.map((v,p)=>'<div class="house"><i class="symbol s'+p+'"></i><span class="who">'+G.houses[p]+(p===0?" · 你":"")+'</span><span class="score">'+v+'<small>票</small></span></div>').join("");
}
function renderMap(tide){
  const planning=game.stage==="plan", row=game.history[turn()], positions=[[30,30],[68,26],[70,62],[38,67]];
  $("boardstatus").textContent="第 "+nn(turn()+1)+" / 06 潮 · "+tide.name;
  $("pins").innerHTML=G.fields.map((field,i)=>{
    const [x,y]=positions[i],detail=planning?"价 "+tide.prices[i]+(game.draft[i]?" · 我派 "+game.draft[i]:""):winnerText(row.districts[i]);
    const label=planning?"给"+field+"加派一人":"查看"+field+"本潮结算";
    return '<button id="pin'+i+'" class="pin '+((planning&&game.draft[i])?"engaged":"")+'" style="left:'+x+'%;top:'+y+'%" data-pin="'+i+'" aria-label="'+label+'"'+disabled(planning&&!remaining())+'><span class="letter">'+G.codes[i]+'</span><strong>'+field+'</strong><small>'+detail+'</small></button>';
  }).join("");
}
function orderRow(tide,i){
  const ops=[[-1,"−","减派"],[1,"+","加派"]];
  const controls=ops.map(([delta,txt,label])=>btn(txt,'id="step'+i+(delta===1?"p":"m")+'" data-d="'+i+'" data-n="'+delta+'" aria-label="'+G.fields[i]+label+'一人"'+disabled(delta===1?!remaining():!game.draft[i]),""));
  return '<div class="row">'+nameCell(i)+'<span class="price">'+tide.prices[i]+'</span><div class="step">'+controls[0]+'<span>'+game.draft[i]+'</span>'+controls[1]+'</div></div>';
}
function renderPlan(tide){
  const planning=game.stage==="plan", row=game.history[turn()];
  const title=planning?"秘密配给":game.history.length===6?"赛季结算":"开封结算";
  let out='<div class="planhead"><h2 id="plantitle">'+title+'</h2><span class="stamp">'+(planning?"白鹭社 · 私笺":"三社 · 公示")+'</span></div>';
  if(planning){
    out+='<div class="crew"><div><b class="number">'+nn(remaining())+'</b><span>人待派</span></div><div class="pips" aria-hidden="true">'+Array.from({length:8},(_,i)=>'<i class="'+(i>=remaining()?"spent":"")+'"></i>').join("")+'</div></div>';
    out+='<div class="minihead"><span>盐区</span><span>盐价</span><span>派工人数</span></div>'+G.fields.map((_,i)=>orderRow(tide,i)).join("");
    const high=tide.prices.indexOf(Math.max(...tide.prices)), price=tide.prices[high];
    out+='<div class="actions"><p class="rulehint">独占 '+G.codes[high]+' 得 '+price+' 票；两社并列各得 '+Math.floor(price/2)+' 票。无人区不计票。</p><div class="actionmeta"><span>三社同时开票</span>'+btn("均分八人",'id="balance"',"textbtn")+'</div>'+btn("封笺开票"+(remaining()?" · 还差 "+remaining()+" 人":" →"),'id="commit"'+disabled(!!remaining()),"commit")+'</div>';
  }else{
    const scores=G.totals(game.history),best=Math.max(...scores),leaders=G.houses.filter((_,p)=>scores[p]===best);
    out+='<div class="revealBody">'+(game.history.length===6?'<strong>'+leaders.join("、")+(leaders.length>1?"并列胜出":"胜出")+' · '+best+' 票</strong><br>':'')+'白鹭社本潮获得 <b>'+row.gain[0]+'</b> 票，含连堤 '+row.links[0]+' 票。</div>';
    out+=row.districts.map((d,i)=>'<div class="resultrow">'+nameCell(i)+'<span>'+winnerText(d)+' · '+(d.winners.length>1?"各 ":"")+'+'+d.award+'</span></div>').join("");
    out+='<div class="actions"><div class="actionmeta"><span>第 '+nn(turn()+1)+' 潮 · '+tide.name+'</span>'+btn("查看三社派工",'id="detail"',"textbtn")+'</div>'+btn(game.history.length<6?"进入下一潮 →":"逐潮复盘 →",'id="next"',"commit")+'</div>';
  }
  $("plan").innerHTML=out;
}
function renderCalendar(){
  const ts=G.season(game.seed);
  $("tides").innerHTML=ts.map((t,i)=>'<button class="tide '+(forecast===i?"active ":"")+(i===turn()?"current":"")+'" data-forecast="'+i+'" id="tide'+i+'" aria-pressed="'+(forecast===i)+'"><span>'+nn(i+1)+'</span><strong>'+t.name+'</strong></button>').join("");
  $("forecast").textContent=ts[forecast].name+"盐价　"+G.fields.map((f,d)=>G.codes[d]+" "+ts[forecast].prices[d]).join("　 /　");
}
function renderLog(){
  $("logCount").textContent=game.history.length+" / 6 潮已开";
  $("log").innerHTML=game.history.length?game.history.map((r,i)=>'<div class="logrow"><b>'+nn(i+1)+' · '+r.tide.name+'</b><span>你 ＋'+r.gain[0]+' 票</span>'+btn("复盘",'data-review="'+i+'"',"textbtn")+'</div>').reverse().join(""):'<p class="empty">首封尚未开启。三社开票后，可在这里核对各区派工与所得盐票。</p>';
}
function render(){const tide=G.season(game.seed)[turn()];renderStandings();renderMap(tide);renderPlan(tide);renderCalendar();renderLog();}
function show(title,html){$("modalTitle").textContent=title;$("modalBody").innerHTML=html;if(!dialog.open)dialog.showModal();dialog.scrollTop=0;}
function rules(){
  show("玩法",'<div class="bodytext"><p>你执白鹭社，与赤帆行、青堤会争夺四洲盐场的盐票。六潮结束，累计票数最高的盐社获胜，同分共享席位。</p><ol><li>每潮各社各领八名盐工。点地图地名或右侧加减号秘密派工。三社交笺后同时公开。</li><li>每区人手最多者取该区全部盐价。并列第一者平分、向下取整；无人派工则无人得票。</li><li>一社独占两个相邻区，另得两票。环堤次序为 A—B—C—D—A，平手不算独占。</li><li>每潮盐工全数归队，盐价按六潮历更替。赤帆行倾向高价盐田，青堤会倾向连堤；两家会参考你上一潮的部署。</li></ol><p class="boxnote">例：结晶台盐价 7，你和赤帆各派 3 人、青堤派 2 人。你与赤帆各得 3 票，此区不能连堤。</p></div>');
}
function edgeDescription(result) {
  return result.edges.length?result.edges.map(e=>G.houses[e.house]+" "+G.codes[e.from]+"—"+G.codes[e.to]+" ＋2").join("，"):"本潮没有相邻独占区";
}
function fieldAward(d,p){return d.winners.includes(p)?d.award:0;}
function transferControls(r) {
  const sources=r.orders[0].map((v,i)=>v>0?i:-1).filter(i=>i>=0);
  const opt=(i,selected)=>'<option value="'+i+'"'+(selected?' selected':'')+'>'+G.codes[i]+' '+G.fields[i]+'</option>';
  return '<details class="trial" id="trial"><summary>如果调动一名盐工</summary><p>保留两家对手的原部署，重算白鹭社的一次调工。</p><div class="trialcontrols"><label>调出<select id="trialFrom">'+sources.map(i=>opt(i,false)).join("")+'</select></label><span>→</span><label>调入<select id="trialTo">'+G.fields.map((_,i)=>opt(i,i===(sources[0]+1)%4)).join("")+'</select></label></div><div id="trialResult" aria-live="polite"></div></details>';
}
function updateTrial() {
  const row=game.history[reviewTurn], source=+$("trialFrom").value, dest=$("trialTo");
  if(!row)return;
  if(+dest.value===source)dest.value=String((source+1)%4);
  for(const option of dest.options)option.disabled=Number(option.value)===source;
  const target=+dest.value, alt=G.tryTransfer(row,source,target), delta=alt.gain[0]-row.gain[0];
  const summary=delta===0?"票数持平":delta>0?"多得 "+delta+" 票":"少得 "+(-delta)+" 票";
  const parts=[source,target].map(d=>G.codes[d]+" 区 "+fieldAward(row.districts[d],0)+" → "+fieldAward(alt.districts[d],0));
  parts.push("连堤 "+row.links[0]+" → "+alt.links[0]);
  $("trialResult").innerHTML='<strong>白鹭社本潮 '+row.gain[0]+' → '+alt.gain[0]+' 票，'+summary+'</strong><div>'+parts.join("　·　")+'</div><div>试调后三社票数　'+alt.gain.join(" / ")+'</div>';
}
function review(i){
  const r=game.history[i];if(!r)return;reviewTurn=i;
  let body='<div class="bodytext"><p>第 '+nn(i+1)+' 潮 · '+r.tide.name+'。表中三社数字为派工人数。</p></div><table class="replaytable"><thead><tr><th>盐区 / 价</th>'+G.houses.map(h=>'<th>'+h+'</th>').join("")+'<th>开票</th></tr></thead><tbody>';
  body+=r.districts.map((d,j)=>'<tr><th>'+G.codes[j]+' / '+r.tide.prices[j]+'</th>'+d.counts.map((v,p)=>'<td>'+(d.winners.includes(p)?'<b>'+v+'</b>':v)+'</td>').join("")+'<td>'+winnerText(d)+(d.winners.length>1?" 各":" ")+'+'+d.award+'</td></tr>').join("");
  body+='<tr><th>连堤票</th>'+r.links.map(v=>'<td>+'+v+'</td>').join("")+'<td>—</td></tr><tr><th>本潮总票</th>'+r.gain.map(v=>'<td><b>'+v+'</b></td>').join("")+'<td>—</td></tr></tbody></table>';
  const total=G.totals(game.history.slice(0,i+1));
  body+='<p class="edgenote"><b>环堤</b>　'+edgeDescription(r)+'</p>'+transferControls(r)+'<p class="boxnote">至本潮累计　'+total.map((v,p)=>G.houses[p]+" "+v).join(" · ")+'</p><div class="modalactions">'+btn("← 上一潮",'data-review="'+(i-1)+'"'+disabled(i===0))+btn("下一潮 →",'data-review="'+(i+1)+'"'+disabled(i===game.history.length-1))+'</div>';
  show("逐潮复盘",body);updateTrial();
}
function book(){
  show("潮册",'<div class="bodytext"><p>赛季种子　<b>'+esc(game.seed)+'</b><br>已开 '+game.history.length+' 潮。'+(storageMessage?esc(storageMessage):"当前浏览器自动保存你的配给与议事簿。")+'</p><p>导出的 JSON 潮册可以换设备续局或逐潮复盘。导入将替换当前赛季，可先导出备份。</p></div><div class="modalactions">'+btn("导出潮册",'id="export"',"soft primary")+btn("导入潮册",'id="import"')+'</div><p id="modalFeedback" role="status" class="boxnote"></p>');
}
function newSeason(){
  show("开新赛季",'<div class="bodytext"><p>相同种子会重现潮序和对手策略。开局后将替换当前进度。</p><label>赛季种子（最多 40 字）<input class="seedinput" id="seed" maxlength="40" value="四洲-'+Math.floor(Math.random()*90000+10000)+'"></label></div><div class="modalactions">'+btn("开始新赛季",'id="start"',"soft primary")+btn("先导出当前赛季",'id="export"')+'</div><p id="modalFeedback" role="status" class="boxnote"></p>');
}
function download(){const blob=new Blob([JSON.stringify(snapshot(),null,2)],{type:"application/json"}), url=URL.createObjectURL(blob), a=document.createElement("a");a.href=url;a.download="盐议会-潮册.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);msg("已生成潮册文件。");}
function adjust(i,n){
  if(game.stage!=="plan"||i<0||i>3||game.draft[i]+n<0||(n>0&&!remaining()))return;
  focusAfter(()=>game.draft[i]+=n);
}
document.addEventListener("click",e=>{
  const b=e.target.closest("button");if(!b||b.disabled)return;
  if(b.dataset.d!==undefined){adjust(+b.dataset.d,+b.dataset.n);return;}
  if(b.dataset.pin!==undefined){if(game.stage==="plan")adjust(+b.dataset.pin,1);else review(turn());return;}
  if(b.dataset.review!==undefined){review(+b.dataset.review);return;}
  if(b.dataset.forecast!==undefined){forecast=+b.dataset.forecast;renderCalendar();$("tide"+forecast).focus({preventScroll:true});return;}
  switch(b.id){
    case "rulesButton":rules();break;
    case "bookButton":book();break;
    case "newButton":newSeason();break;
    case "close":dialog.close();break;
    case "balance":if(game.stage==="plan")focusAfter(()=>game.draft=[2,2,2,2]);break;
    case "commit":if(game.stage==="plan"&&!remaining()){
      focusAfter(()=>{game.history.push(G.play(game.seed,game.history,game.draft));game.stage="reveal";game.draft=empty();});$("next").focus({preventScroll:true});}break;
    case "next":if(game.history.length===6)review(0);else if(game.stage==="reveal"){focusAfter(()=>{game.stage="plan";forecast=turn();});$("step0p").focus({preventScroll:true});}break;
    case "detail":review(turn());break;
    case "export":download();break;
    case "import":$("file").click();break;
    case "start":{const seed=$("seed").value.trim();if(!seed){msg("请输入赛季种子。");break;}game=fresh(seed);forecast=0;save();render();dialog.close();window.scrollTo(0,0);break;}
  }
});
dialog.addEventListener("change",e=>{if(e.target.id==="trialFrom"||e.target.id==="trialTo")updateTrial();});
dialog.addEventListener("click",e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close();}});
$("file").addEventListener("change",async e=>{
  const f=e.target.files[0];e.target.value="";if(!f)return;
  try{if(f.size>16384)throw Error();const imported=G.decode(JSON.parse(await f.text()));game=imported;forecast=turn();save();render();dialog.close();msg("潮册已载入。");}catch{msg("潮册无效，原赛季仍然保留。");}
});
forecast=turn();render();
