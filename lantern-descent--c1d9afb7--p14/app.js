'use strict';
const E=Lantern, $=id=>document.getElementById(id);
const KEY='lantern-descent.p14.game.v1';
let c,s,saved=true,previousFocus=null,damaged=false;
try {const raw=localStorage.getItem(KEY);const game=raw && E.restore(raw);if(game){c=game.c;s=game.s;}else if(raw)damaged=true;} catch {saved=false;}
if(!c){c=E.cave('LIMESTONE');s=E.start(c);}
function persist(){try{localStorage.setItem(KEY,E.save(c,s));saved=true;}catch{saved=false;}}
function textEl(tag,txt,cls){const n=document.createElement(tag);n.textContent=txt;if(cls)n.className=cls;return n;}
function button(txt,cls,fn){const b=textEl('button',txt,cls);b.type='button';b.onclick=fn;return b;}
function choose(action){
 const next=E.act(c,s,action);if(next===s)return;
 const active=document.activeElement;
 const restoreFocus=active?.classList.contains('route') || active?.matches('#scout,#extract');
 s=next;damaged=false;persist();draw();
 if(restoreFocus && !document.querySelector('dialog[open]')){
   const fallback=document.querySelector(s.status==='active'?'.route:not(:disabled)':'#choices button');
   if(!document.activeElement || document.activeElement===document.body || active.disabled)fallback?.focus({preventScroll:true});
 }
}
function bearing(id){
 const a=c.nodes[s.at],b=c.nodes[id],dx=b.x-a.x,dy=b.depth-a.depth;
 if(!dy)return dx<0?'向左横穿':'向右横穿';
 if(Math.abs(dx)<80)return dy>0?'向下深入':'向上攀行';
 return (dx<0?'左':'右')+(dy>0?'下方':'上方');
}
function contents(id,system=c){const n=system.nodes[id];return n.item?'矿样 · '+n.item:n.cache?'补给 · 4 格灯油':'空洞室';}
function mapPosition(state) {
 if(state.status==='active')return {id:state.at,kind:'live',label:'当前位置'};
 if(state.status==='lost')return {id:state.at,kind:'dark',label:'灯灭地点'};
 return {id:0,kind:'surface',label:'已返回地表'};
}
// Project site positions, then draw symbols in CSS-pixel coordinates. Even on a
// 320px phone, labels retain their text size and route targets remain 44px wide.
function plot(system,state,svg,interactive,previousRoom=null) {
 const keep=svg.querySelector('title');svg.replaceChildren(keep);
 const width=svg.clientWidth,height=svg.clientHeight;
 if(!width || !height)return;
 svg.setAttribute('viewBox','0 0 '+width+' '+height);
 const el=Plate.el, routes=E.exits(system,state.at),ids=E.known(system,state);
 const compact=width<520;
 const points=system.nodes.map(n=>({x:n.x*width/740,y:n.y*height/421}));
 const marker=mapPosition(state), playing=state.status==='active';
 const lampId=svg.id+'-light';
 const defs=el('defs'),grad=el('radialGradient',{id:lampId});
 [['0%','#f7d492','.46'],['55%','#efa85f','.12'],['100%','#efa85f','0']].forEach(([offset,color,op])=>grad.append(el('stop',{offset,'stop-color':color,'stop-opacity':op})));
 defs.append(grad);svg.append(defs);
 for(const edge of system.edges){
   if(!state.seen.includes(edge.a)&&!state.seen.includes(edge.b))continue;
   const a=points[edge.a],b=points[edge.b],dx=b.x-a.x,dy=b.y-a.y;
   const wiggle=((edge.a*7+edge.b*13)%16-8)*height/421;
   const d='M '+a.x+' '+a.y+' C '+(a.x+dx*.48)+' '+(a.y+dy*.26+wiggle)+', '+(a.x+dx*.48)+' '+(a.y+dy*.75-wiggle)+', '+b.x+' '+b.y;
   const both=state.seen.includes(edge.a)&&state.seen.includes(edge.b);
   svg.append(el('path',{d,fill:'none',stroke:'#14291f','stroke-width':both?9:6,'stroke-linecap':'round',opacity:both?.95:.62}));
   const lastLeg=previousRoom!==null&&((edge.a===previousRoom&&edge.b===state.at)||(edge.b===previousRoom&&edge.a===state.at));
   svg.append(el('path',{d,fill:'none',stroke:lastLeg?'#f5ae62':both?'#cfca9d':'#bcc0a3','stroke-width':lastLeg?3:both?1.8:1.4,'stroke-dasharray':both?'none':'4 5','data-leg':lastLeg?'last':'other'}));
 }
 const center=points[marker.id];
 if(marker.kind==='live')svg.append(el('ellipse',{cx:center.x,cy:center.y,rx:compact?42:83,ry:compact?32:57,fill:'url(#'+lampId+')'}));
 for(const id of ids){
   const n=system.nodes[id],p=points[id],isMarker=id===marker.id,seen=state.seen.includes(id);
   const index=routes.findIndex(e=>e.id===id), available=interactive&&playing&&index>=0;
   const origin=state.method==='winch'&&state.at===id;
   const active=interactive&&available&&state.oil>=E.moveCost(state,routes[index]);
   const g=el('g',{transform:'translate('+p.x+' '+p.y+')',class:active?'hot':''});
   g.setAttribute('data-room',id);
   if(isMarker)g.setAttribute('data-mark',marker.kind);
   if(origin)g.setAttribute('data-origin','winch');
   const title=seen?n.name:state.scouted.includes(id)?contents(id,system):'未知洞室';
   g.append(el('title',{},title+(isMarker?' · '+marker.label:origin?' · 绞车起点':active?' · 可进入':'')));
   const gold=isMarker||origin;
   if(seen){
     const d='M -29 2 Q -26 -3 -19 -6 L -12 -12 L -3 -10 L 3 -13 L 10 -9 L 15 -10 L 24 -5 L 29 1 L 25 7 Q 17 11 8 10 L -2 12 L -13 9 L -22 8 Z';
     g.append(el('path',{d,transform:compact?'scale(.74 .82)':'scale(1)',fill:gold?'#4b4830':'#1a2a21',stroke:gold?'#e8bc71':'#8e9c7c','stroke-width':1.4}));
   }else g.append(el('circle',{r:compact?10:12,fill:'#304538',stroke:'#e2ddbd','stroke-width':1.4,'stroke-dasharray':'3 3'}));
   if(isMarker&&marker.kind==='live'){
     g.append(el('circle',{r:8,fill:'#f0ad57',stroke:'#432f20','stroke-width':1.3}));
     g.append(el('path',{d:'M -3 4 L -2 -3 L 2 -3 L 3 4 Z M -2 -5 Q 0 -9 2 -5',fill:'none',stroke:'#3f3328','stroke-width':1.4}));
   }else if(isMarker||origin){
     const symbol=origin?'M -6 0 L 0 -6 L 6 0 L 0 6 Z':marker.kind==='surface'?'M -4 7 V -7 L 6 -5 L -4 0':'M -5 -5 L 5 5 M 5 -5 L -5 5';
     g.append(el('path',{d:symbol,fill:'none',stroke:'#ffca80','stroke-width':2,'stroke-linejoin':'round'}));
   }else{
     const char=available?String(index+1):seen?'·':'?';
     g.append(el('text',{x:0,y:4.5,'text-anchor':'middle',fill:'#fff6d8','font-family':'monospace','font-size':14,'font-weight':'bold'},char));
   }
   if(seen||state.scouted.includes(id)){
     const label=origin?'绞车起点':isMarker&&marker.kind==='surface'?'地表归队':isMarker&&marker.kind==='dark'?'灯灭地点':seen?n.name:n.item?'矿样':n.cache?'补给':'空室';
     g.append(el('text',{x:0,y:compact?21:25,'text-anchor':'middle',fill:gold?'#ffce82':'#e0e6cf',stroke:'#26382f','stroke-width':3.5,'paint-order':'stroke','font-size':12,'font-family':'Arial, Noto Sans CJK SC, sans-serif'},label));
   }
   if(active){g.append(el('circle',{r:22,fill:'transparent','data-target':id}));g.onclick=()=>choose(id);}
   svg.append(g);
 }
}
const endingTitles={win:'标本归档',short:'提前收队',lost:'灯火熄灭'};
function draw(){
 const playing=s.status==='active',path=E.returnRoute(c,s),routes=E.exits(c,s.at);
 $('seed-tag').textContent='洞区 / '+c.seed;
 if($('stone').dataset.seed!==c.seed){Plate.strata($('stone'),c.seed);$('stone').dataset.seed=c.seed;}
 plot(c,s,$('routes'),true);
 const marker=mapPosition(s);
 $('position-legend').textContent=marker.label;
 $('position-key').className='dot '+marker.kind;
 $('oil').replaceChildren(document.createTextNode(String(s.oil)),textEl('small',' 格'));
 $('count').replaceChildren(document.createTextNode(String(s.status==='lost'?0:s.bag.length)),textEl('small',' / 3 种'));
 $('gauge').replaceChildren();$('gauge').className=s.oil<=path.length+2?'low':'';
 for(let i=0;i<Math.max(E.OIL,s.oil);i++)$('gauge').append(textEl('i','',i<s.oil?'on':''));
 $('oil-note').textContent='新洞道耗油 1–2 格，走向已勘测洞室只需 1 格。';
 $('box').replaceChildren();
 const bag=s.status==='lost'?[]:s.bag;
 for(let i=0;i<Math.max(3,bag.length);i++){
   const item=bag[i],slot=textEl('div','',item?'spec full':'spec empty');
   slot.append(item?Plate.gem(E.SPECIMENS.indexOf(item)):textEl('i',''),textEl('span',item||'待采集'));$('box').append(slot);
 }
 $('turn').textContent='行动 '+String(s.history.length).padStart(2,'0');
 $('journal').textContent=s.message;$('save-state').textContent=damaged?'上次存档损坏，已开启初始洞区。':saved?'进度保存在此浏览器。':'浏览器禁止保存，本局进度仅在此页有效。';
 $('return').textContent=playing?(s.at===0?'当前位置 · 地表':'已知回程最少 '+path.length+' 格'):(s.status==='lost'?'最后测点 · '+c.nodes[s.at].name:s.method==='winch'?'绞车撤离 · 地表归队':'步行撤离 · 地表归队');
 $('route-head').textContent=playing?'选择通道':'勘探结案';
 $('choices').replaceChildren();
 $('actions').hidden=!playing;$('actions').style.display=playing?'flex':'none';
 if(playing){
   routes.forEach((e,index)=>{
    const destination=c.nodes[e.id],seen=s.seen.includes(e.id),lit=s.scouted.includes(e.id);
    const title=seen?destination.name:lit?contents(e.id):bearing(e.id)+'洞口';
    const cost=E.moveCost(s,e);
    const b=button('','route',()=>choose(e.id));b.dataset.to=e.id;
    b.setAttribute('aria-label',(index+1)+' '+title+'，耗油 '+cost+' 格');
    b.append(textEl('b',String(index+1)),textEl('strong',title),textEl('small',(seen||lit?bearing(e.id):'未探')+' · '+cost+' 格灯油'));b.disabled=s.oil<cost;
    $('choices').append(b);
   });
   $('scout').disabled=s.oil<1||!routes.some(e=>!s.seen.includes(e.id)&&!s.scouted.includes(e.id));
   $('extract').textContent=s.at===0?'结束勘探 ↑':'绞车撤退 ↑';$('extract').disabled=s.at===0&&!s.history.some(Number.isInteger);
 }else{
   const end=textEl('div','','ending');
   end.append(textEl('strong',endingTitles[s.status]),textEl('p','交回 '+bag.length+' 种矿样 · 已勘测 '+s.seen.length+' 间 · '+(s.method==='surface'?'步行返回':s.method==='winch'?'绞车返回':'灯油耗尽')));
   end.append(button('回看行动日志','log-open',()=>showLog(E.readLog(E.save(c,s)))),button('同洞重试','',()=>begin(c.seed)),button('新洞区 ↗','',newCave));$('choices').append(end);
 }
}
function begin(seed){$('sheet').close();if(seed!==c.seed)c=E.cave(seed);s=E.start(c);damaged=false;persist();draw();$('choices').querySelector('button')?.focus({preventScroll:true});}
function modal(kicker,title){
 const d=$('sheet'),body=$('dialog-body');if(!d.open)previousFocus=document.activeElement;
 d.classList.remove('log-sheet');d.setAttribute('aria-label',title);
 body.replaceChildren(textEl('p',kicker,'dialog-kicker'),textEl('h2',title));
 if(!d.open)d.showModal();return body;
}
$('sheet').addEventListener('close',()=>{if(previousFocus?.isConnected)previousFocus.focus({preventScroll:true});});
function help(){
 const body=modal('FIELD MANUAL','勘探须知'),ul=textEl('ul','');
 ['点地图洞口或通道按钮移动。键盘数字对应通道，S 探照，R 撤退。','进入新洞室会取得矿物或补给。手中三种矿样走回井口即可结案。','探照消耗一格灯油，揭示相邻洞室的物资。旧油罐可补四格，每处仅能取一次。','绞车可随时撤出井下，但最后装入的一种矿样会掉落。灯油耗尽仍在井下且没有补给，整箱遗失。','相同洞区编号可复现每条路线。每次行动自动保存。'].forEach(t=>ul.append(textEl('li',t)));
 body.append(ul,button('继续勘探','dlg-btn primary',()=>$('sheet').close()));
}
function newCave(){
 const body=modal('EXPEDITION REGISTER','更换洞区');
 body.append(textEl('p','输入旧编号重探，或用随机编号开始。新勘探会替换本机当前进度。'));
 const label=textEl('label','洞区编号'),input=document.createElement('input');input.maxLength=24;input.value='KARST-'+Array.from(crypto.getRandomValues(new Uint16Array(1)),n=>n.toString(36).toUpperCase().padStart(4,'0'))[0];label.append(input);
 const controls=textEl('div','','dlg-actions');controls.append(button('进入洞区','dlg-btn primary',()=>begin(input.value)),button('取消','dlg-btn',()=>$('sheet').close()));body.append(label,controls);
 input.onkeydown=e=>{if(e.key==='Enter')begin(input.value);};input.focus();input.select();
}
function extract(){
 if($('extract').disabled||s.status!=='active')return;
 const winch=!!s.at,n=Math.max(0,s.bag.length-(winch?1:0)),body=modal('EXTRACTION',winch?'呼叫绞车？':'封存标本并结案？');
 body.append(textEl('p',(winch?'立即返回地表。'+(s.bag.length?'最近取得的'+s.bag.at(-1)+'会遗落。':'箱中尚无标本。'):'步行返回保留全部矿样。')+'本次可交回 '+n+' 种矿样，'+(n>=3?'达到采样目标。':'不足三种，将记为提前收队。')));
 const controls=textEl('div','','dlg-actions');controls.append(button('继续探索','dlg-btn',()=>$('sheet').close()),button('确认撤出','dlg-btn primary',()=>{$('sheet').close();choose(winch?'winch':'surface');$('choices').querySelector('button')?.focus({preventScroll:true});}));body.append(controls);
}
$('help').onclick=help;$('change').onclick=newCave;$('scout').onclick=()=>choose('scout');$('extract').onclick=extract;
window.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.metaKey||e.altKey||e.repeat||$('sheet').open||s.status!=='active')return;
 if(/^[1-9]$/.test(e.key)){const target=$('choices').querySelectorAll('button')[Number(e.key)-1];if(target&&!target.disabled){e.preventDefault();target.click();}}
 else if(e.key.toLowerCase()==='s'){e.preventDefault();$('scout').click();}
 else if(e.key.toLowerCase()==='r'){e.preventDefault();extract();}
});
draw();

new ResizeObserver(()=>plot(c,s,$('routes'),true)).observe($('routes').parentElement);
