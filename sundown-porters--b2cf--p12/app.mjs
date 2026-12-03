import {compile,phases,initial,step,solve,replay,neighbor,directions,shadows} from './engine.mjs';
import {yards} from './levels.mjs';
import {draw,hit} from './scene.mjs';

const levels=yards.map(compile), $=id=>document.getElementById(id);
const labels={U:'上',R:'右',D:'下',L:'左',W:'等'}, glyph={U:'↑',R:'→',D:'↓',L:'←',W:'·'};
const keyName='sundown-porters-campaign-1';
const fresh=()=>({v:1,i:0,paths:levels.map(()=>''),bests:levels.map(()=>null)});
function load(){
  const clean=fresh();
  try{
    const raw=JSON.parse(localStorage.getItem(keyName));
    if(!raw||raw.v!==1)return clean;
    if(Number.isInteger(raw.i)&&levels[raw.i])clean.i=raw.i;
    for(let i=0;i<levels.length;i++){
      for(const k of ['paths','bests']){
        const path=raw[k]?.[i];if(typeof path!=='string'||!/^[URDLW]*$/.test(path))continue;
        try{const session=replay(levels[i],path);if(k==='paths'||session.kind==='won')clean[k][i]=path;}catch{}
      }
    }
  }catch{}
  return clean;
}
const game=load();let mode='both',message=null,filmPath='',filmIndex=0;
const yard=()=>levels[game.i], path=()=>game.paths[game.i];
const format=n=>String(n).padStart(2,'0');
const coord=(l,p)=>String.fromCharCode(65+p%l.width)+(Math.floor(p/l.width)+1);
const stopped=k=>k!=='safe';
function save(){try{localStorage.setItem(keyName,JSON.stringify(game));$('storage').textContent='当前进度已自动保存至本机';}catch{$('storage').textContent='浏览器存储不可用，本次进度留在当前页面';}}
function source(l,ids){return ids.map(x=>x==='roof'?'廊檐':(l.posts[x].movable?'轨柱':'石柱')+String(x+1)).join('、')||'无遮阴';}
function showMessage(title,body,kind='normal',button=null){
  const el=$('message');el.className='message '+kind;el.replaceChildren();
  const wrap=document.createElement('div'), b=document.createElement('b');b.textContent=title+'　';wrap.append(b,document.createTextNode(body));el.append(wrap);
  if(button){const btn=document.createElement('button');btn.textContent=button[0];btn.onclick=button[1];el.append(btn);}
}
function selectYard(i){game.i=i;mode='both';message=null;save();render();}
function undo(){if(!path())return;game.paths[game.i]=path().slice(0,-1);message=['已撤步','恢复到上一拍的柱位和日影。'];save();render();}
function move(a){
  const l=yard(),{state,kind}=replay(l,path());if(stopped(kind))return;
  const r=step(l,state,a);
  if(r.kind==='blocked'){
    const why={wall:'院墙或边界挡住了去路。',fixed:'灰色石柱固定在地面。',jam:'柱前有阻挡，无法向该方向推动。'};
    message=['未消耗拍数',why[r.why]??'无效动作。'];render();return;
  }
  game.paths[game.i]+=a;
  if(r.kind==='won'&&(game.bests[game.i]===null||path().length<game.bests[game.i].length))game.bests[game.i]=path();
  message=null;save();render();
}
function displayMessage(l,s){
  const r=s.frames.at(-1);
  if(s.kind==='won'){
    const more=game.i<levels.length-1;
    showMessage('已送达',path().length+' 拍，底片已入暗房。', 'won',
      more?['下一院 →',()=>selectYard(game.i+1)]:['查看送件记录',()=>openFilm(path())]);return;
  }
  if(s.kind.startsWith('exposed')){
    const late=s.kind==='exposed-next';
    showMessage(late?'下拍曝光':'本拍曝光',coord(l,s.state.p)+' · '+(late?'落脚时有影，转向'+phases[s.state.phase][2]+'后失去遮阴。':'落脚时朝'+phases[r.phase][2]+'投影，未能遮住底片。'),'danger',['撤步重试',undo]);return;
  }
  if(message){showMessage(...message);return;}
  if(!r){showMessage('送件任务',l.tip);return;}
  showMessage(r.pushed>=0?'已推柱':r.action==='W'?'原地等候':'安全落脚',coord(l,s.state.p)+' · 本拍由'+source(l,r.nowShade)+'遮挡，下拍由'+source(l,r.nextShade)+'接手。');
}
function render(){
  const l=yard(),s=replay(l,path()),r=s.frames.at(-1),failed=s.kind.startsWith('exposed');
  const phase=failed?r.phase:s.state.phase;
  $('count').textContent=format(game.bests.filter(x=>x!==null).length)+' / '+format(levels.length);
  $('yards').value=String(game.i);$('yardTag').textContent='COURT '+format(l.id)+' / '+l.en;$('yardName').textContent=l.name;
  $('beat').textContent='行动 '+format(path().length)+' 拍';
  $('now').textContent=phases[phase][3]+' '+phases[phase][2];$('next').textContent=phases[(phase+1)%8][3]+' '+phases[(phase+1)%8][2];
  $('phases').replaceChildren(...phases.map((item,i)=>{const el=document.createElement('span');el.textContent=item[3];el.title='影向'+item[2];el.className=i===phase?'active':i===(phase+1)%8?'upcoming':'';return el;}));
  for(const btn of document.querySelectorAll('[data-view]'))btn.setAttribute('aria-pressed',String(btn.dataset.view===mode));
  for(const btn of document.querySelectorAll('[data-act]'))btn.disabled=stopped(s.kind);
  $('undo').disabled=!path();$('hint').disabled=stopped(s.kind);$('restart').disabled=!path();
  draw($('scene'),l,s.state,{mode,phase,failed});
  $('scene').setAttribute('aria-label','院图，当前位置 '+coord(l,s.state.p)+'，暗门 '+coord(l,l.goal)+'。本拍影向'+phases[phase][2]+'，下拍影向'+phases[(phase+1)%8][2]+'。方向键移动，空格等待。');
  displayMessage(l,s);$('note').textContent=l.story;
  $('recent').textContent='动作 '+([...path().slice(-12)].map(a=>glyph[a]).join(' ')||'—')+'　/　最佳 '+(game.bests[game.i]?.length??'—')+' 拍';
}
function openFilm(actions){filmPath=actions;filmIndex=actions.length;renderFilm();if(!$('log').open)$('log').showModal();}
function renderFilm(){
  const l=yard(),s=replay(l,filmPath.slice(0,filmIndex)),r=s.frames.at(-1),failed=s.kind.startsWith('exposed');
  draw($('film'),l,s.state,{mode:'both',phase:r?.phase??s.state.phase,failed});
  $('back').disabled=!filmIndex;$('forth').disabled=filmIndex===filmPath.length;
  $('frame').textContent=format(filmIndex)+' / '+format(filmPath.length);
  $('frameText').textContent=r?('第 '+filmIndex+' 拍 · '+labels[r.action]+(r.pushed>=0?'（推柱）':'')+' · '+coord(l,r.after.p)+'。本拍'+phases[r.phase][3]+' '+source(l,r.nowShade)+'，下拍'+phases[r.after.phase][3]+' '+source(l,r.nextShade)+'。'+({won:'送达。','exposed-now':'本拍曝光。','exposed-next':'下拍曝光。',safe:'安全。'}[r.kind])):('起点 '+coord(l,l.start)+'。底片尚未出发。');
  $('best').disabled=game.bests[game.i]===null;
}
for(const [i,l] of levels.entries()){const o=document.createElement('option');o.value=i;o.textContent=format(l.id)+' '+l.name;$('yards').add(o);}
$('yards').onchange=e=>selectYard(Number(e.target.value));
for(const b of document.querySelectorAll('[data-act]'))b.onclick=()=>move(b.dataset.act);
for(const b of document.querySelectorAll('[data-view]'))b.onclick=()=>{mode=b.dataset.view;render();};
$('scene').onclick=e=>{
  const l=yard(),p=hit($('scene'),e,l),s=replay(l,path());if(p<0||stopped(s.kind))return;
  for(const [a,[dx,dy]] of Object.entries(directions))if(neighbor(l,s.state.p,dx,dy)===p){move(a);return;}
  const post=s.state.posts.indexOf(p),ph=s.state.phase;
  const info=post>=0?((l.posts[post].movable?'可推轨柱':'固定石柱')+'，影长 '+l.posts[post].h+' 格。'):l.field[p]==='#'?'矮墙，阻挡行走与柱影。':
    ('本拍'+source(l,shadows(l,s.state.posts,ph).get(p)??[])+'，下拍'+source(l,shadows(l,s.state.posts,(ph+1)%8).get(p)??[])+'。');
  message=['查看 '+coord(l,p),info];render();
};
$('undo').onclick=undo;$('restart').onclick=()=>{game.paths[game.i]='';message=['重新开局','底片回到起点，柱位与日相已复原。'];save();render();};
$('hint').onclick=()=>{const route=solve(yard(),replay(yard(),path()).state).path;
  message=route?['下一步提示',route[0]==='W'?'留在脚下，等一拍。':'朝'+labels[route[0]]+'走一格。']:['这条路已走不通','撤回一次推柱，或重新开局。'];render();};
$('rulesBtn').onclick=()=>$('rules').showModal();$('logBtn').onclick=()=>openFilm(path());
for(const b of document.querySelectorAll('.close'))b.onclick=()=>b.closest('dialog').close();
$('back').onclick=()=>{filmIndex--;renderFilm();};$('forth').onclick=()=>{filmIndex++;renderFilm();};
$('best').onclick=()=>openFilm(game.bests[game.i]);
$('download').onclick=()=>{
  const l=yard(),s=replay(l,filmPath);
  const data={format:'sundown-route-v1',yard:l.id,name:l.name,actions:filmPath,ending:s.kind,frames:s.frames};
  const blob=new Blob([JSON.stringify(data,null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');
  a.href=url;a.download='sundown-court-'+format(l.id)+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
};
document.addEventListener('keydown',e=>{
  if(e.ctrlKey||e.metaKey||e.altKey||e.repeat||document.querySelector('dialog[open]')||e.target.tagName==='SELECT')return;
  const k=e.key.toLowerCase();
  if(k===' '&&e.target.tagName==='BUTTON')return;
  const a={arrowup:'U',arrowright:'R',arrowdown:'D',arrowleft:'L',w:'U',d:'R',s:'D',a:'L',' ':'W'}[k];
  if(a){e.preventDefault();move(a);}else if(k==='z'){e.preventDefault();undo();}
});
render();
