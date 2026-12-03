"use strict";
const $=s=>document.querySelector(s);
const {rounds,score,groups,pose,figure}=Dance;
const phrases=["A1","A2","B1","B2"];
let names=["1","2","3","4"], all=rounds(4),r=0,t=0,timer=null;
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const label=id=>esc(names[id]);
const pad=n=>String(n).padStart(2,"0");
const roundNo=()=>all.length-1;
let drill=null,station=0;
function describe(rows){
  const {active,waiting}=groups(rows);
  return {neighbors:active.map(([i,j])=>names[rows[i].id]+" × "+names[rows[j].id]).join("　"),
    ends:waiting.map(i=>(i===0?"队首 ":"队尾 ")+names[rows[i].id]).join("　")||"本轮全员入组"};
}
function floor(rows,elapsed){
  const {active,waiting}=groups(rows), gap=64,top=58,h=top*2+(rows.length-1)*gap;
  const px=x=>212+x*116, py=y=>top+y*gap;
  const dolls=pose(rows,elapsed).map(p=>{
    const id=label(p.id), shade=p.wait?"#775a37":"#214743", fill=p.role?"#fff5da":shade;
    return '<g transform="translate('+px(p.x)+' '+py(p.y)+')">'+(drill?.id===p.id?'<circle r="21.5" fill="none" stroke="#a84428" stroke-width="2.5"/>':'')+'<title>'+id+(p.role?'乙':'甲')+(p.wait?' 候场':' 入组')+'</title><g transform="rotate('+p.heading+')"><path d="M-7 -15 L0 -26 L7 -15" fill="'+shade+'"/></g><circle r="17.5" fill="'+fill+'" stroke="'+shade+'" stroke-width="2"/><text y="5" fill="'+(p.role?shade:'#fff')+'" font-size="'+(Array.from(names[p.id]).length>2?8.5:13)+'" font-weight="750">'+id+'</text></g>';
  }).join("");
  const pairs=active.map(([i,j],k)=>'<path d="M93 '+(py(i)-12)+' h-8 v'+(gap+24)+' h8" stroke="#7b9885" stroke-width="1.5" fill="none"/><text x="58" y="'+(py(i+.5)+4)+'" class="gnum">组 '+pad(k+1)+'</text>').join("");
  const outs=waiting.map(i=>'<rect x="111" y="'+(py(i)-26)+'" width="203" height="52" fill="none" stroke="#805f39" stroke-width="1.8" stroke-dasharray="6 3"/><text x="58" y="'+(py(i)+4)+'" fill="#755337">候场</text>').join("");
  const lanes=rows.map((_,i)=>'<line x1="116" x2="307" y1="'+py(i)+'" y2="'+py(i)+'" stroke="#a9bba9" stroke-dasharray="2 6"/>').join("");
  return '<svg role="img" aria-label="沿队首至队尾的舞者和面向" viewBox="0 0 420 '+h+'" xmlns="http://www.w3.org/2000/svg"><g text-anchor="middle" font-family="sans-serif" font-size="11" fill="#405e51"><text x="212" y="18">▲　队 首</text><text x="212" y="'+(h-9)+'">队 尾　▼</text><path d="M154 32V'+(h-32)+' M270 32V'+(h-32)+'" stroke="#a1b6a5" stroke-width="1"/>'+lanes+pairs+outs+dolls+'</g></svg>';
}
function guide(repeat=false){
 const pending=Dance.returns(all[r],all[r+1]);
 const previous=r>0?all[r-1]:(repeat?all[roundNo()-1]:null);
 const entering=t<8 && previous?Dance.returns(previous,all[r]):[];
 const target=$("#endguide");
 target.hidden=!pending.length&&!entering.length;
 const nextRound=r+1===roundNo()?"续跳第 1 轮":"第 "+(r+2)+" 轮";
 target.innerHTML=(pending.length?'<h3>候场者现在怎么走</h3><p>'+Dance.waitingCue(t)+'</p>'+
   pending.map(e=>'<p class="endrow"><b>'+e.side+' '+label(e.id)+'</b>　换边后朝'+e.facing+'，'+nextRound+'迎 '+label(e.neighbor)+'</p>').join(""):"")+
   (entering.length?'<h3>这一句谁回场</h3>'+entering.map(e=>'<p class="endrow"><b>'+label(e.id)+' 与 '+label(e.neighbor)+'</b>　从'+e.side+'回场的是 '+label(e.id)+'，与新邻右肩绕背。</p>').join(""):"");
}
function render(){
 const rows=all[r],f=figure(t),desc=describe(rows);
 $("#round").value=r;$("#beat").value=t;$("#beatout").textContent=pad(t+1)+" / 64";
 $("#count").textContent=f.phrase+"  ／  "+pad(f.start+1)+"—"+pad(f.start+f.len)+" 拍";
 $("#cue").textContent=f.cue;$("#how").textContent=f.how;$("#measure").textContent="第 "+(r+1)+" 轮 / "+roundNo();
 const upcoming=score[(score.indexOf(f)+1)%score.length],final=f===score.at(-1)&&r===roundNo()-1&&!drill?.steps.at(-1).repeat;
 const callAt=f.start+f.len-4, ready=t>=callAt;
 $("#lead").textContent=(ready?"现在预叫":"第 "+(callAt+1)+" 拍预叫")+"　"+(final?"回到起位，停":upcoming.cue);
 $("#lead").classList.toggle("active",ready);
 $("#neighbors").textContent=desc.neighbors;$("#ends").textContent=desc.ends;
 guide(Boolean(drill?.steps[station].repeat));
 showLesson();
 $("#board").innerHTML=floor(rows,t);$("#board").classList.toggle("tall",names.length>5);
 for(const b of $("#phrases").children){b.classList.toggle("on",b.textContent===f.phrase);b.setAttribute("aria-pressed",b.textContent===f.phrase)}
 $("#previous").disabled=!r&&!t;$("#next").disabled=r===roundNo()-1 && f===score.at(-1);
 $("#play").textContent=timer?"Ⅱ 暂停":"▶ 走拍";
}
function stop(){clearInterval(timer);timer=null}
function jump(round,beat){stop();drill=null;r=round;t=beat;render()}
function showLesson(){
 $("#lesson").hidden=!drill;
 if(!drill)return;
 const step=drill.steps[station],end=drill.event;
 $("#stopname").textContent=names[drill.id]+" · "+drill.side+"　"+(station+1)+" / "+drill.steps.length+"　"+(step.repeat?"续跳 ":"")+"第 "+(r+1)+" 轮 · 第 "+(t+1)+" 拍";
 $("#task").textContent=step.task+(station>=drill.steps.length-2?" 来邻编号 "+names[end.neighbor]+"。":"");
 $("#backstop").disabled=station===0;
 $("#forestop").textContent=station===drill.steps.length-1?"再练一次":"下一站";
 $("#lessonhint").textContent="舞图中的红圈跟随这对。打印排练包会附上本段的摆牌练习单。";
}
function gotoStation(index){
 stop();station=index;
 const step=drill.steps[index];r=step.r;t=step.t;render();
}
$("#begin").onclick=()=>{drill=Dance.endDrill(all,Number($("#pair").value),$("#edge").value);gotoStation(0);$("#lesson").scrollIntoView({block:"nearest"});$("#forestop").focus({preventScroll:true})};
$("#backstop").onclick=()=>gotoStation(station-1);
$("#forestop").onclick=()=>gotoStation((station+1)%drill.steps.length);
$("#leave").onclick=()=>{drill=null;render();$("#begin").focus()};
for(const selector of ["#pair","#edge"])$(selector).onchange=()=>{drill=null;render()};
function reset(){
 all=rounds(names.length);$("#pair").innerHTML=names.map((n,i)=>'<option value="'+i+'">'+esc(n)+'</option>').join("");$("#pair").value="1";$("#round").innerHTML=all.slice(1).map((_,i)=>'<option value="'+i+'">'+pad(i+1)+" / "+pad(roundNo())+'</option>').join("");jump(0,0);
}
function play(){
 if(timer){stop();render();return}
 drill=null;timer=setInterval(()=>{
  if(t<63)t++;else if(r<roundNo()-1){r++;t=0}else{r=0;t=0;stop()}
  render();
 },60000/Number($("#speed").value));render();
}
$("#phrases").innerHTML=phrases.map((p,i)=>'<button data-index="'+i+'">'+p+'</button>').join("");
$("#phrases").onclick=e=>{if(e.target.dataset.index)jump(r,16*Number(e.target.dataset.index))};
$("#round").onchange=e=>jump(Number(e.target.value),0);
$("#beat").oninput=e=>jump(r,Number(e.target.value));
$("#speed").onchange=()=>{if(timer){stop();play()}};
$("#play").onclick=play;
$("#next").onclick=()=>{const f=figure(t),end=f.start+f.len;if(end<64)jump(r,end);else if(r+1<roundNo())jump(r+1,0)};
$("#previous").onclick=()=>{const f=figure(t);if(t>f.start)jump(r,f.start);else if(f.start)jump(r,figure(t-1).start);else if(r)jump(r-1,60)};
$("#setup").onclick=()=>{stop();render();$("#n").value=names.length;$("#names").value=names.join(" ");$("#validation").textContent="";$("#config").showModal()};
$("#n").onchange=e=>{const n=Number(e.target.value);if(n>=3&&n<=12&&Number.isInteger(n))$("#names").value=Array.from({length:n},(_,i)=>String(i+1)).join(" ")};
$("#cancel").onclick=()=>$("#config").close();
$("#apply").onclick=()=>{
 const n=Number($("#n").value), ids=$("#names").value.trim().split(/\s+/);
 if(!Number.isInteger(n)||n<3||n>12||ids.length!==n||ids.some(k=>!k||Array.from(k).length>4)||new Set(ids).size!==n){$("#validation").textContent="请输入 3–12 对，编号数量须与对数相同。每个编号应独一且最多四个字。";return}
 names=ids;reset();$("#config").close();
};
$("#config form").onsubmit=e=>{e.preventDefault();$("#apply").click()};
$("#list").innerHTML=phrases.map(p=>'<div class="phrase"><b>'+p+'</b>'+score.filter(f=>f.phrase===p).map(f=>'<p><small>'+pad(f.start+1)+'–'+pad(f.start+f.len)+'</small>'+f.name+'</p>').join("")+'</div>').join("");
function mapFigure(f) {
 const rows=all[0].slice(0,2);
 const x=p=>64+p.x*70,y=p=>28+p.y*52;
 const points=Array.from({length:33},(_,i)=>pose(rows,f.start+i*f.len/32));
 const tracks=points[0].map((p,i)=>{
  const col=p.role?"#87502f":"#245c57", samples=points.map(frame=>frame[i]), mid=samples[11];
  return '<polyline points="'+samples.map(q=>x(q)+','+y(q)).join(" ")+'" fill="none" stroke="'+col+'" stroke-width="1.7" stroke-dasharray="'+(p.role?'3 2':'none')+'"/><circle cx="'+x(mid)+'" cy="'+y(mid)+'" r="2.8" fill="'+col+'"/><circle cx="'+x(p)+'" cy="'+y(p)+'" r="7" fill="'+col+'"/><text x="'+x(p)+'" y="'+(y(p)+3)+'" fill="white" text-anchor="middle" font-size="8">'+(p.role?'乙':'甲')+'</text>';
 }).join("");
 return '<svg viewBox="0 0 128 108" xmlns="http://www.w3.org/2000/svg">'+tracks+'</svg>';
}
function drillDiagram(d,step,returning){
 const e=d.event,n=names.length;
 const top=e.side==="队首"?0:n-2;
 const people=pose(all[step.r],step.t).filter(p=>p.id===e.id || (returning&&p.id===e.neighbor));
 const tokens=people.map(p=>{
   const x=65+p.x*70,y=28+(p.y-top)*50;
   return '<g transform="translate('+x+' '+y+')"><g transform="rotate('+p.heading+')"><path d="M-4 -8 L0 -15 L4 -8" fill="#24443d"/></g><circle r="10" fill="'+(p.role?'#faf7e8':'#24443d')+'" stroke="#24443d"/><text y="3" fill="'+(p.role?'#24443d':'white')+'" font-size="8" text-anchor="middle">'+(p.role?'乙':'甲')+'</text><text x="12" y="3" font-size="8">'+label(p.id)+'</text></g>';
 }).join('');
 return '<svg viewBox="0 0 139 104" aria-label="两排放大图"><path d="M30 10v84 M100 10v84" stroke="#b4c2ba" stroke-dasharray="2 3"/>'+tokens+'</svg>';
}
function sheets(){
 let k=0;const sheet=(title,body)=>'<section class="sheet"><div class="folio">NEXT NEIGHBORS　/　'+pad(++k)+'</div><h1>'+title+'</h1>'+body+'</section>';
 let html=sheet("领舞口令卡",'<p>《下一轮的邻居》　｜　长列双对不正位　｜　单次推进　｜　64 拍</p><h2>起位与预叫</h2><p>乐队侧为队首。舞伴隔列相望，从队首起相邻两对成组。奇数排面向队尾，甲在图左；偶数排面向队首，甲在图右。同列迎面者是邻居。若最后一对落单，先等一轮。</p><p>先把名牌按下一页摆好。上音乐前教一遍。练习时在每个动作起拍前四拍预叫。首句在音乐前叫，后续轮次在旧轮第 61 拍预叫。</p><table><tr><th>乐句</th><th>动作拍</th><th>提前喊出的口令</th><th>预叫起拍</th></tr>'+score.map(f=>'<tr><td>'+f.phrase+'</td><td>'+pad(f.start+1)+'–'+pad(f.start+f.len)+'</td><td><b>'+f.cue+'</b></td><td>'+(f.start?pad(f.start-3):'开场前 / 旧轮 61')+'</td></tr>').join("")+'</table><h2>队端的口令</h2><p class="note">「到头等一轮，换边回头看。」候场者留在同排。B2 前八拍，舞伴在端点对换左右，转向队内。最后四拍看向来人，下一轮才接右肩绕背。</p><p>末轮第 64 拍后恢复起位，可停乐或从头再跳。</p>');
 for(let start=0;start<names.length;start+=6){
 const subset=names.slice(start,start+6);
 html+=sheet("舞者名牌",'<p>沿虚线剪开，每对各执甲、乙一张。队首朝纸顶。初始从上往下依序摆排，照纸面左右放牌。甲乙仅是固定的个人标识。</p><div class="tags">'+subset.map((name,j)=>{
  const i=start+j;return (i%2?["乙","甲"]:["甲","乙"]).map(role=>'<div class="tag"><small>起始第 '+(i+1)+' 排 · '+(i%2?'朝队首 ↑':'朝队尾 ↓')+'</small><p><b>'+esc(name)+'</b> '+role+'</p></div>').join("");
 }).join("")+'</div><h2>摆牌方法</h2><p>面对同列邻居，二对之间留出一个四人方形。每式照走位页移动；穿过时，同列两人交换前后。落单的那排整轮留在队端，只在 B2 交换左右并回头。</p>');
 }
 for(const p of phrases)html+=sheet(p+"　逐句走位",'<p>取开场第一组四枚牌，图顶朝队首。圆圈文字为起点，细线为各人的路；小圆点标出走过约三分之一时的位置。甲实线，乙虚线。其他组同步照做。</p>'+score.filter(f=>f.phrase===p).map(f=>'<div class="mapblock">'+mapFigure(f)+'<div><small>'+pad(f.start+1)+'–'+pad(f.start+f.len)+' 拍</small><h2>'+f.name+'</h2><p>'+f.how+'</p></div></div>').join("")+'<p class="note">'+({A1:'接 A2：放开右手，一起面向这四人的中心。',A2:'接 B1：退回原列后松开邻居，把右手伸向组心。',B1:'接 B2：从左手星回到各自的角，改为四人牵手。',B2:'接下一轮：穿过旧邻后，直接看前方同列的新邻。没有新邻的对，停在队端，候完整一轮。'}[p])+'</p>');
 for(let start=0;start<roundNo();start+=8)html+=sheet("逐轮邻居与候场",'<p>从队首向队尾读编号。箭头表示本轮的推进方向。候场者的箭头先朝外，下一轮朝内。</p><table class="roster"><tr><th>轮</th><th>队首 → 队尾</th><th>相邻对</th><th>候场 → 下轮迎</th></tr>'+all.slice(start,Math.min(roundNo(),start+8)).map((rows,i)=>{
  const d=describe(rows),endPairs=Dance.returns(rows,all[start+i+1]).map(e=>e.side+' '+names[e.id]+' → '+names[e.neighbor]).join('　');return '<tr><td>'+pad(start+i+1)+'</td><td>'+rows.map(o=>label(o.id)+(o.dir>0?'↓':'↑')).join(' ')+'</td><td>'+esc(d.neighbors)+'</td><td>'+esc(endPairs||d.ends)+'</td></tr>';
 }).join('')+'</table><p>共 '+roundNo()+' 轮。最后一次穿过后回到开场的编号、排位与方向。</p>');
 if(drill){
   const e=drill.event;
   const windows=[drill.steps.find(s=>s.t===48),drill.steps.find(s=>s.t===56),drill.steps.at(-1)];
   const vignettes=windows.map((step,i)=>'<div><b>'+["换边起位","换边落位","新邻到位"][i]+'</b>'+drillDiagram(drill,step,i===2)+'</div>').join("");
   html+=sheet("队端摆牌练习",'<p>'+label(e.id)+' 对 · '+e.side+'候场 · 回场迎 '+label(e.neighbor)+'</p><p>剪下本包的名牌。从逐轮清单找到下表第一行的轮次摆好全队。领舞者念动作，每到一站就停下来，检查这对的排、边、面向与同列新邻。</p><table><tr><th>轮</th><th>拍</th><th>摆牌动作</th></tr>'+drill.steps.map(step=>'<tr><td>'+(step.repeat?'续跳 ':'')+(step.r+1)+'</td><td>'+(step.t+1)+'</td><td>'+step.task+'</td></tr>').join("")+'</table><h2>回场自检</h2><p class="note">'+label(e.id)+' 从'+e.side+'朝'+e.facing+'。图左的'+e.left+'位迎 '+label(e.neighbor)+' 的'+e.right+'位；图右的'+e.right+'位迎 '+label(e.neighbor)+' 的'+e.left+'位。</p><h2>名牌怎么摆</h2><p>队首在上。三幅图只画指定的一对，最后一幅加入同列新邻。实心为甲，空心为乙。</p><div class="vignettes">'+vignettes+'</div>');
 }
 $("#paper").innerHTML=html;
}
window.addEventListener("beforeprint",sheets);$("#print").onclick=()=>{stop();render();sheets();window.print()};
reset();
