'use strict';
const G=Crossing, $=id=>document.getElementById(id), buttons=(s)=>Array.from(document.querySelectorAll(s));
const safe=t=>String(t).replace(/[&<>"']/g,k=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[k]));
let seed='024', commands=[], game, history=[], cursor=0;
try {const saved=JSON.parse(localStorage.getItem('crossing-stakes.v1'));if(saved && typeof saved.seed==='string' && Array.isArray(saved.commands)){G.replay(saved.seed,saved.commands); seed=saved.seed;commands=saved.commands;}} catch {}
function rebuild(){game=G.newGame(seed);history=[game];for(const c of commands){game=G.act(game,c);history.push(game);}}
function persist(){try{localStorage.setItem('crossing-stakes.v1',JSON.stringify({seed,commands}));}catch{}}
function advance(c){game=G.act(game,c);commands.push(c);history.push(game);persist();render();}
function reset(s){seed=s;commands=[];rebuild();persist();$('dialog').close();render();}
const xy=[[[60,234],[142,157],[219,141],[306,190],[393,244],[476,235],[552,173],[638,108],[734,124],[821,81]],[[60,277],[146,287],[224,253],[306,190],[389,115],[477,124],[552,173],[643,237],[735,243],[821,189]]];
const colors=['#ae401f','#146d6b'];
function map(s,detail=false){
 const ink='#354137',sand='#faf8e9';
 let a='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 350" role="img" aria-label="双轨路线地图，脊线 '+s.pos[0]+' 格，溪线 '+s.pos[1]+' 格"><image href="terrain.svg" width="880" height="350" preserveAspectRatio="none"/>';
 const label=(x,y,t,size=14,anchor='start',fill=ink)=>'<text x="'+x+'" y="'+y+'" font-family="DejaVu Sans Mono, Noto Sans CJK SC, sans-serif" font-weight="bold" font-size="'+size+'" text-anchor="'+anchor+'" fill="'+fill+'" stroke="#eeefdc" stroke-width="3" paint-order="stroke">'+t+'</text>';
 a+='<g opacity=".42" stroke="#677768" stroke-width=".7" stroke-dasharray="3 6">'+[100,260,420,580,740].map(x=>'<path d="M'+x+' 0v350"/>').join('')+[75,180,285].map(y=>'<path d="M0 '+y+'h880"/>').join('')+'</g>';
 a+=label(24,32,'N',13,'middle')+'<path d="m24 37-6 18 6-4 6 4Z" fill="'+ink+'"/>'+label(48,34,'北鞍垭口',22)+label(49,55,'NORTH SADDLE',11);
 a+=label(348,74,'▲   石 屏 岭',13,'middle','#6b765a')+label(653,301,'≈   鸣 石 溪 谷',13,'middle','#597267');
 for(let r=0;r<2;r++){
  const pts=xy[r].map(p=>p.join(',')).join(' ');
  a+='<polyline points="'+pts+'" fill="none" stroke="'+sand+'" stroke-width="9" stroke-linejoin="round"/><polyline points="'+pts+'" fill="none" stroke="'+colors[r]+'" stroke-width="4.5" '+(r?'stroke-dasharray="9 4"':'')+' stroke-linejoin="round"/>';
 }
 for(let r=0;r<2;r++) xy[r].forEach(([x,y],i)=>{
  if(G.GATES.includes(i))return;
  a+='<circle cx="'+x+'" cy="'+y+'" r="6" fill="'+sand+'" stroke="'+colors[r]+'" stroke-width="2.8"/>';
  if(i>0 && i<9) a+=label(x,y+(r?23:-15),i,13,'middle',colors[r]);
 });
 for(const n of G.GATES){
  const [x,y]=xy[0][n];a+='<rect x="'+(x-9)+'" y="'+(y-9)+'" width="18" height="18" rx="2" transform="rotate(45 '+x+' '+y+')" fill="#fbf1cf" stroke="'+ink+'" stroke-width="2.5"/>'+label(x,y+4,n,12,'middle')+label(x,y+36,'交点 '+n,13,'middle');
 }
 a+=label(821,57,'A 峰 · 9',15,'middle',colors[0])+label(821,220,'B 峰 · 9',15,'middle',colors[1]);
 for(let r=0;r<2;r++){
  const [x,y]=xy[r][s.anchor[r]];const dy=r?1:-1;
  if(s.anchor[r]>0)a+='<g stroke="'+colors[r]+'" stroke-width="2"><path d="M'+(x-11)+' '+y+'v'+(dy*25)+'h12l-3 '+(-dy*4)+' 3 '+(-dy*4)+'h-12" fill="'+sand+'"/></g>';
  const [px,py]=xy[r][s.pos[r]], off=s.pos[0]===s.pos[1]&&G.GATES.includes(s.pos[r])?(r?14:-14):0;
  a+='<g transform="translate('+(px+off)+' '+py+')"><circle r="14" fill="'+colors[r]+'" stroke="'+sand+'" stroke-width="3"/><text y="5" text-anchor="middle" font-family="monospace" font-size="16" font-weight="bold" fill="white">'+(r?'B':'A')+'</text></g>';
 }
 a+='<path d="M24 323v4h50v-4m-25 0v4" fill="none" stroke="'+ink+'" stroke-width="2"/>'+label(85,330,'0 — 1 KM',11)+label(851,328,'FIELD SURVEY   /   CS–13',11,'end');
 return a+'</svg>';
}
const pips={1:[4],2:[0,8],3:[0,4,8],4:[0,2,6,8],5:[0,2,4,6,8],6:[0,2,3,5,6,8]};
function dice(ds){return '<div class="dice" aria-label="四枚骰子 '+ds.join('、')+'">'+ds.map(v=>'<div class="die" aria-hidden="true">'+pips[v].map(k=>'<i class="pip" style="grid-area:'+(1+Math.floor(k/3))+'/'+(k%3+1)+'"></i>').join('')+'</div>').join('')+'</div>';}
function action(c,t,cls='primary'){return '<button class="'+cls+'" data-c="'+c+'">'+t+'</button>';}
function risk(s){const v=G.slide(s.pos,s.anchor,s.last);return '若下掷失手　'+v.trace.map((d,i)=>(i?'牵动':'')+G.ROUTES[d.r]+' '+d.from+'→'+d.to).join('，');}
function panel(s){
 let h='';const rs=G.routes(s.dice,s.pos);
 if(s.phase==='pick'){
  h='<h3>选择配对</h3><p class="hint">每行是四骰的一种分法。选一组行进，余组和 ≥ 7 可多走一格。</p>';
  rs.forEach((row,i)=>{h+='<div class="pair"><b class="pairtag">'+['Ⅰ','Ⅱ','Ⅲ'][i]+'</b>'+row.map((o,j)=>{
    const nums=o.ids.map(k=>s.dice[k]).join('+');
    const distance = o.legal ? Math.min(o.steps, 9 - s.pos[o.r]) : 0;
    return '<button class="option r'+o.r+'" data-c="pick:'+(i*2+j)+'" '+(!o.legal?'disabled':'')+' aria-label="'+nums+'='+o.sum+'，'+(o.legal?G.ROUTES[o.r]+'前进'+distance+'格':'不可选')+'">'+nums+' <span> '+(o.legal?G.ROUTES[o.r]+' +'+distance:o.r<0?'无路':'已登顶')+'</span></button>';
  }).join('')+'</div>';});
 } else if(s.phase==='gate'){
  h='<h3>交点 '+s.gate+' · 为一队设锚</h3><p class="hint">锚点能拦住本队的滑落。另一队仍可能被交点牵动。</p><div class="actions">'+[0,1].map(r=>action('anchor:'+r,G.ROUTES[r]+'锚至 '+s.pos[r],r?'secondary':'primary')).join('')+'</div>';
 } else if(s.phase==='press'){
  h='<h3>继续攀登，还是扎营？</h3><p class="hint">'+safe(s.message)+'</p><div class="readout">'+risk(s)+'</div><div class="actions">'+action('roll','继续掷骰 ↗')+action('bank','扎营保本','secondary')+'</div>';
 } else if(s.phase==='camp'){
  h='<h3>第 '+s.day+' 日收队</h3><p class="hint">'+safe(s.message)+'</p><div class="readout">明日从脊线 '+s.pos[0]+'、溪线 '+s.pos[1]+' 出发。</div>'+action('next','次日出发 →');
 } else {
  h='<h3>'+(s.result==='win'?'双峰会师 · 胜利':'行程结束 · 未能会师')+'</h3><p class="hint">'+safe(s.message)+' 第 '+s.day+' 日，脊线 '+s.pos[0]+'/9、溪线 '+s.pos[1]+'/9。</p><div class="actions"><button class="primary" id="sameAgain">同图再战</button><button class="secondary" id="endReview">复盘此局</button></div>';
 }
 return dice(s.dice)+'<div class="playBody">'+h+'</div>';
}
function render(){
 const s=game;
 $('days').innerHTML='<div class="micro">行程日</div><b>'+String(s.day).padStart(2,'0')+'</b><small> / 05</small><div class="daybar">'+Array.from({length:5},(_,i)=>'<i class="'+(i<s.day?'on':'')+'"></i>').join('')+'</div><small>目标 · 双线各登 9 格</small>';
 $('mapNumber').textContent='图幅 / '+seed;
 $('board').innerHTML=map(s); $('throwNo').textContent='投掷 / '+String(s.i+1).padStart(2,'0');$('play').innerHTML=panel(s);
 $('progress').innerHTML=G.ROUTES.map((n,r)=>'<div class="team"><b>'+n+' '+(r?'B':'A')+'</b><i><b style="width:'+s.pos[r]/9*100+'%"></b></i><span>'+s.pos[r]+' / 9　<small>锚 '+s.anchor[r]+'</small></span></div>').join('');
 $('log').innerHTML=history.slice(-3).reverse().map(h=>'<div class="logrow"><b>DAY '+String(h.day).padStart(2,'0')+'</b><span class="entry">'+safe(h.message)+'</span></div>').join('');
 buttons('[data-c]').forEach(b=>b.onclick=()=>advance(b.dataset.c));
 if($('sameAgain'))$('sameAgain').onclick=()=>reset(seed);
 if($('endReview'))$('endReview').onclick=review;
}
function openDialog(body){$('dialogBody').innerHTML=body;if(!$('dialog').open)$('dialog').showModal();$('dialog').scrollTop=0;}
$('rulesBtn').onclick=()=>openDialog('<h2>玩法手册</h2><p>五个行程日内，让脊线 A 与溪线 B 都抵达第 9 格，并在当天结算。</p><ol><li>四枚骰有三种两两分法。选一组，点数和 4–6 走脊线，8–10 走溪线。余组和至少 7 时走 2 格，否则 1 格。登顶的线不能再走。</li><li>向前抵达或越过 3、6 号交点，立即选一队，把它的锚升到当前位置。起点锚在 0。</li><li>选择扎营可固定双线并结束一天。继续掷骰若所有分法都无路，则失手。</li><li>失手时，上次前进的队伍退 3 格，受自己的锚截停。每向下越过一个交点（从该点或上方跌到该点以下），另一队退 2 格。它也可能牵动前队；每个交点每次失手只触发一次。剩余位置就是次日锚点。</li><li>新日第一掷也可能失手，此时原地收队。每局骰序由图幅种子决定，同一图幅可逐步复盘。</li></ol>');
$('closeDialog').onclick=()=>$('dialog').close();
$('resetBtn').onclick=()=>{openDialog('<h2>重开 / 换图</h2><p>当前图幅 '+safe(seed)+'。开始新行程将替换当前棋局与日志。图幅 024 使用固定练习骰序。</p><label for="seedIn">图幅种子</label><input id="seedIn" maxlength="24"><div class="actions"><button id="seedGo" class="primary">开始此图</button><button id="newMap" class="secondary">随机新图</button></div>');$('seedIn').value=seed;$('seedGo').onclick=()=>{if($('seedIn').value.trim())reset($('seedIn').value.trim());};$('newMap').onclick=()=>reset(String(crypto.getRandomValues(new Uint32Array(1))[0]).padStart(4,'0'));};
function review(){cursor=history.length-1;showFrame();}
function showFrame(){const f=history[cursor],c=commands[cursor-1]||'start';
 const names={start:'开始',pick:'分配骰子',anchor:'交点设锚',bank:'扎营保本',next:'次日出发',roll:'继续掷骰'};
 openDialog('<h2>决策回放</h2><div class="steps">步骤 '+cursor+' / '+commands.length+'　·　第 '+f.day+' 日</div><div class="reviewmap">'+map(f)+'</div><p><b>'+names[c.split(':')[0]]+'</b>　骰面 '+f.dice.join(' / ')+'<br>'+safe(f.message)+'</p><p>锚点　脊线 '+f.anchor[0]+'　溪线 '+f.anchor[1]+'</p><div class="actions"><button class="secondary" id="prev" '+(cursor?'':'disabled')+'>← 上一步</button><button class="secondary" id="nextFrame" '+(cursor===commands.length?'disabled':'')+'>下一步 →</button></div>');
 $('prev').onclick=()=>{cursor--;showFrame();$('prev').focus();};$('nextFrame').onclick=()=>{cursor++;showFrame();$('nextFrame').focus();};
}
$('reviewBtn').onclick=review;
rebuild();render();
