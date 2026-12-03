"use strict";
const G=Rally, $=id=>document.getElementById(id);
const STORE="cloudmark.rally.flight.v1";
const pad=n=>String(n).padStart(2,"0");
let c=G.course(9),actions=[],states=[G.initial(c)],showForecast=true,replayAt=null,best={};
function restore(){
  try {
    const data=JSON.parse(localStorage.getItem(STORE));
    if(!data || !Array.isArray(data.actions) || data.actions.length>G.LIMIT)return;
    const candidate=G.course(data.seed), restored=G.replay(candidate,data.actions);
    c=candidate;actions=data.actions;states=restored;showForecast=data.forecast!==false;
    best=Object.fromEntries(Object.entries(data.best||{}).filter(([k,v])=>+k>=1 && +k<=96 && Number.isInteger(v) && v>0 && v<=G.LIMIT));
  } catch { /* A corrupt or unavailable local store starts a fresh flight. */ }
}
function save(){try{localStorage.setItem(STORE,JSON.stringify({seed:c.seed,actions,forecast:showForecast,best}));}catch{}}
const state=()=>states[replayAt===null?states.length-1:replayAt];
const position=i=>{const [x,y]=G.coord(i);return [59+84*x+42*(y%2),63+77*y];};
const tag=(i)=>i===c.home?"机场":i===c.marks[0]?"A 标":i===c.marks[1]?"B 标":"";
function line(a,b,style){const [x,y]=position(a),[u,v]=position(b);return '<path d="M'+x+' '+y+'L'+u+' '+v+'" '+style+'/>';}
function marker(x,y,label,active){
  const color=active?"#a74425":"#344f40";
  const shift=label==="H"?-24:-26;
  return '<g transform="translate('+x+' '+(y+shift)+')"><rect x="-12" y="-12" width="24" height="21" rx="3" fill="'+color+'" stroke="#fbf8e8" stroke-width="1.5"/><text text-anchor="middle" y="4" font-family="monospace" font-size="15" font-weight="800" fill="#fffbe5">'+label+'</text></g>';
}
function drawMap(s){
  const therm=G.thermals(c,s.turn),future=G.thermals(c,s.turn+1), flying=s.outcome==="flying" && replayAt===null;
  const target=c.marks[s.mark],neighbors=new Map();
  if(flying)for(let d=0;d<6;d++){const n=G.neighbor(s.cell,d);if(n>=0)neighbors.set(n,d);}
  let img='<g fill="none" stroke="#516c4b" stroke-width="0.85" opacity=".37">';
  for(let i=0;i<35;i++)for(let d=0;d<3;d++){const n=G.neighbor(i,d);if(n>=0)img+=line(i,n,"");}
  img+='</g><g class="maptext"><text x="76" y="26">北 岬 岭</text><text x="466" y="415">榆 林 坡</text><text x="275" y="220" transform="rotate(11 275 220)">栎 溪</text></g>';
  for(let i=0;i<35;i++){
    const [x,y]=position(i);
    if(therm[i]) {
      const r=11+therm[i]*3;
      img+='<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="#77b693" fill-opacity=".58" stroke="#407c59" stroke-width="2"/><circle cx="'+x+'" cy="'+y+'" r="'+(r-4)+'" fill="none" stroke="#e9f4d7" stroke-width="1.2"/>';
    }
    if(showForecast && future[i])img+='<circle cx="'+x+'" cy="'+y+'" r="'+(23+future[i])+'" fill="none" class="prediction" stroke="#315d47" stroke-width="2.6" stroke-dasharray="5 3"/>';
  }
  const track=states.slice(0,s.turn+1).map(k=>position(k.cell).join(",")).join(" ");
  img+='<polyline points="'+track+'" fill="none" stroke="#fcf4d7" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/><polyline points="'+track+'" fill="none" stroke="#ac4a26" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>';
  for(let i=0;i<35;i++){
    const [x,y]=position(i),d=neighbors.get(i);
    const r=d===undefined?2.5:7.5;
    img+='<circle class="node" cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+(d===undefined?"#607a58":"#fff9e6")+'" stroke="'+(d===undefined?"none":"#2c5240")+'" stroke-width="2"/>';
    if(tag(i))img+=marker(x,y,i===c.home?"H":i===c.marks[0]?"A":"B",i===target);
  }
  const [x,y]=position(s.cell);
  img+='<g transform="translate('+x+' '+y+')"><circle r="15" fill="#fbecd1" stroke="#9b4023" stroke-width="1.8"/><path d="M0-13 2-3 14 3 13 5 2 2 1 9 5 12 4 13 0 11-4 13-5 12-1 9-2 2-13 5-14 3-2-3Z" fill="#963c23" transform="rotate(32)"/></g>';
  img+='<g transform="translate(633 30)" fill="#3f5944" text-anchor="middle" font-family="monospace" font-size="11"><text y="0">N</text><path d="M0 4-4 16 0 13 4 16Z"/></g><g transform="translate(22 416)" stroke="#456047" stroke-width="1.5"><path d="M0 -4v4h42v-4"/></g><text x="69" y="419" fill="#37503b" font-family="monospace" font-size="9">1/2 格</text>';
  for(const [cell,d] of neighbors){
    const [a,b]=position(cell);
    const expected = future[cell] ? "抵达后盘升可获 "+Math.min(future[cell],G.ALT_MAX-s.alt+1)*100+" 米" : "抵达后静空，盘旋将损失 100 米";
    const projected=G.action(c,s,d);
    const after=projected.outcome!=="flying" ? {finished:"抵达即完赛",landed:"高度用尽，将迫降",sunset:"日落封场"}[projected.outcome] : showForecast ? "下拍预报："+expected : "下拍预报已关闭";
    const title=G.directions[d]+'滑翔'+(tag(cell)?'至'+tag(cell):'')+'，消耗 100 米。'+after;
    img+='<g class="gridkey" tabindex="0" role="button" data-action="'+d+'" aria-label="'+title+'"><title>'+title+'</title><circle cx="'+a+'" cy="'+b+'" r="35" fill="transparent"/><circle class="reach" cx="'+a+'" cy="'+b+'" r="10" fill="none" opacity="0" pointer-events="none"/></g>';
  }
  $("map").innerHTML=img;
}
function eventAt(i){
  if(!i)return "起飞，航向 A 标";
  const s=states[i],prev=states[i-1],a=actions[i-1],diff=(s.alt-prev.alt)*100;
  if(s.outcome==="finished")return "抵达机场，完成竞赛";
  if(s.outcome==="landed")return "高度用尽，野外迫降";
  if(s.outcome==="sunset")return "日落封场，比赛结束";
  if(s.mark>prev.mark)return "绕过 "+(s.mark===1?"A":"B")+" 标，航向"+(s.mark===1?" B 标":"机场");
  if(a===6)return diff>0?"盘升，取得 "+diff+" 米":diff===0?"盘升，已到云底上限":"盘旋未获升力，−100 米";
  return "向"+G.directions[a]+"滑翔，−100 米";
}
function profile(s) {
  const pts=states.slice(0,s.turn+1).map(q=>[3+q.turn*234/G.LIMIT,49-q.alt*4.5]);
  const p=pts.map(v=>v.join(",")).join(" "),last=pts.at(-1);
  $("profile").innerHTML='<path d="M0 4H240M0 26H240M0 49H240" stroke="#b8c7ac" stroke-width=".7" stroke-dasharray="3 3"/><polygon points="3,51 '+p+' '+last[0]+',51" fill="#b4cab0"/><polyline points="'+p+'" fill="none" stroke="#4a7356" stroke-width="2"/><circle cx="'+last[0]+'" cy="'+last[1]+'" r="3" fill="#ad542d"/>';
}
function render(){
  const focusedDirection=document.activeElement?.closest("[data-action]")?.dataset.action;
  const s=state(),flying=s.outcome==="flying",lift=G.thermals(c,s.turn)[s.cell];
  const outcome={flying:"飞行中",finished:"完赛",landed:"迫降",sunset:"日落封场"}[s.outcome];
  $("number").textContent="№ "+String(c.seed).padStart(3,"0");
  $("status").textContent=replayAt===null?outcome:"回放 "+s.turn+" / "+actions.length;
  $("alt").innerHTML=s.alt*100+"<small>m</small>";$("turn").innerHTML=pad(s.turn)+" <small>/ "+G.LIMIT+"</small>";
  $("lift").textContent=lift?"升力 +"+lift*100+" m":"静空 · −100 m";
  $("circle").textContent=replayAt!==null?"下一拍 →":flying?(lift?"⟳  盘升":"⟳  原地盘旋"):"查看本次航迹 →";
  if(flying && replayAt===null)$("circle").textContent+=lift?" · +"+Math.min(lift,G.ALT_MAX-s.alt)*100+" m":" · −100 m";
  $("circle").disabled=replayAt!==null&&replayAt>=actions.length;
  const target=s.mark===0?"A 标":s.mark===1?"B 标":"机场 H";
  $("guide").textContent=replayAt!==null?"回放中。用「上一拍」退回，或退出继续。":flying?"点亮圆点滑翔一格（−100 m）。下一站："+target+"。":s.outcome==="finished"?"成绩 "+s.turn+" 拍，本图最佳 "+best[c.seed]+" 拍。可重飞挑战纪录。":s.outcome==="landed"?"距终点仍有航段。重飞时可提前盘升储备高度。":"28 拍已用尽。缩短绕路或寻找更强的热泡。";
  $("log").innerHTML=Array.from({length:Math.min(3,s.turn+1)},(_,j)=>s.turn-j).map(i=>'<li><time>'+pad(i)+'</time>'+eventAt(i)+'</li>').join("");
  $("lognum").textContent=pad(s.turn)+" 拍";
  $("forecast").setAttribute("aria-pressed",String(showForecast));$("forecast").innerHTML="下拍预报 <b>"+(showForecast?"开":"关")+"</b>";
  $("routebar").innerHTML="<small>打卡顺序</small>"+["A · 北坡","B · 东坪","H · 机场"].map((label,i)=>'<span class="stamp '+(s.mark>i?"done":s.mark===i?"on":"")+'">'+(s.mark>i?"✓ ":"")+label+'</span>').join('<span class="sep">→</span>');
  $("replay").textContent=replayAt===null?"航迹回放":"退出回放";$("replay").disabled=!actions.length;
  $("reset").textContent=replayAt===null?"重新起飞":"← 上一拍";$("reset").disabled=replayAt===0;
  $("maphint").textContent=replayAt!==null?"回放 · 查看逐拍航迹":flying?"点亮白圈，滑翔一格":"本次航线已结束";
  $("circle").classList.toggle("quiet",flying && !lift && replayAt===null);
  drawMap(s);profile(s);
  if(focusedDirection!==undefined){
    const choices=[...$("map").querySelectorAll("[data-action]")];
    const angularDistance=el=>Math.min((+el.dataset.action-focusedDirection+6)%6,(focusedDirection-el.dataset.action+6)%6);
    choices.sort((a,b)=>angularDistance(a)-angularDistance(b));
    (choices[0] || $("circle")).focus({preventScroll:true});
  }
}
function fly(a){
  if(replayAt!==null)return;
  const n=G.action(c,state(),a);
  if(!n)return;
  actions.push(a);states.push(n);
  if(n.outcome==="finished")best[c.seed]=Math.min(best[c.seed]??Infinity,n.turn);
  save();render();$("narrate").textContent=eventAt(n.turn)+"，剩余高度 "+n.alt*100+" 米。";
}
function replayToggle(){if(actions.length){replayAt=replayAt===null?0:null;render();}}
function start(seed){c=G.course(seed);actions=[];states=[G.initial(c)];replayAt=null;save();render();$("dialog").close();$("narrate").textContent="新赛程已起飞，前往 A 标。";}
let dialogOpener=null;
function modal(body){
  dialogOpener=document.activeElement;
  $("dialogbody").innerHTML=body;
  $("dialogbody").querySelector("h2").id="dialogtitle";
  $("dialog").showModal();
}
$("dialog").addEventListener("close",()=>{
  const target=dialogOpener?.isConnected && !dialogOpener.disabled ? dialogOpener : $("courses");
  target.focus({preventScroll:true});
});
$("map").addEventListener("click",e=>{const b=e.target.closest("[data-action]");if(b)fly(+b.dataset.action);});
$("map").addEventListener("keydown",e=>{const b=e.target.closest("[data-action]");if(b && (e.key==="Enter"||e.key===" ")){e.preventDefault();e.stopPropagation();fly(+b.dataset.action);}});
document.addEventListener("keydown",e=>{
  if($("dialog").open || e.repeat || e.ctrlKey || e.metaKey || e.altKey || e.target.matches("input"))return;
  const d=G.codes.indexOf(e.key.toLowerCase());
  if(d>=0){e.preventDefault();fly(d);}
  if(e.code==="Space" && !e.target.closest('button,[role="button"]')){e.preventDefault();if(replayAt===null)fly(6);}
});
$("circle").onclick=()=>{if(replayAt!==null){if(replayAt<actions.length)replayAt++;render();}else if(state().outcome!=="flying")replayToggle();else fly(6);};
$("forecast").onclick=()=>{showForecast=!showForecast;save();render();};
$("replay").onclick=replayToggle;
$("reset").onclick=()=>{if(replayAt!==null){replayAt=Math.max(0,replayAt-1);render();return;}modal('<h2>重飞这张航图？</h2><p>本次航迹将清空。本图最佳成绩会保留。</p><button id="confirm" class="primary">重新起飞</button>');$("confirm").onclick=()=>start(c.seed);};
$("close").onclick=()=>$("dialog").close();
$("help").onclick=()=>modal('<h2>飞行手册</h2><ol><li>每拍可向相邻亮点滑翔一格，消耗 100 米。顺序抵达 A、B，最后返回 H。</li><li>在绿色热泡中盘升，获得 100–300 米，上限 1000 米。热泡会移向邻格、衰减、消散后再形成。虚线预报下一拍位置。</li><li>空中高度归零就迫降。完成最后一格时可以零高度抵达。28 拍日落，拍数越少成绩越好。</li></ol><p>键盘用 Q / E / D / C / Z / A 依次操控西北、东北、东、东南、西南、西。空格盘升。也可用 Tab 选择按钮后回车。</p><p>本机自动续飞。不同航图会改变转弯点与热泡周期。</p>');
$("courses").onclick=()=>{modal('<h2>选择赛程</h2><p>96 张航图各有固定的热泡轨迹。换图会开始新的飞行。</p><form id="courseform"><label>航图编号（1–96） <input id="seed" type="number" required min="1" max="96" step="1" value="'+c.seed+'"></label><button class="primary">按编号起飞</button></form><div class="tools"><button id="random">抽取另一张航图</button></div>');$("courseform").onsubmit=e=>{e.preventDefault();start(Number($("seed").value));};$("random").onclick=()=>start((c.seed-1+1+Math.floor(Math.random()*95))%96+1);};
restore();render();
