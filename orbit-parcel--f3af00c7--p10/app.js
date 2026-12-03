'use strict';
const $=id=>document.getElementById(id);
const key='orbit-parcel.1';
let data={level:0,games:{}};
try{const saved=JSON.parse(localStorage.getItem(key));if(saved&&Number.isInteger(saved.level)&&Levels[saved.level]&&saved.games&&typeof saved.games==='object')data=saved;}catch{}
let p,board,history,active,pending=null,won=false;
function store(){data.games[p.id]={board,history,won};try{localStorage.setItem(key,JSON.stringify(data));}catch{}}
function validSave(a){
 const seeds=Orbit.base(p);
 return Array.isArray(a)&&a.length===seeds.length&&a.every((k,i)=>Number.isInteger(k)&&k>=-1&&k<p.cores.length&&(seeds[i]<0||seeds[i]===k)&&(k<0||a[Orbit.partner(p,i,k)]===k));
}
function say(tag,msg,reasons=[]){
 $('tag').textContent=tag;$('message').textContent=msg;$('reasons').replaceChildren(...reasons.map(t=>{const li=document.createElement('li');li.textContent=t;return li;}));
}
function render(){
 const before=document.activeElement?.dataset.i;
 drawChart($('chart'),p,board,play,pending?[pending.i,pending.j]:[]);
 if(before!==undefined)$('chart').querySelector('[data-i="'+before+'"]')?.focus({preventScroll:true});
 $('proofs').replaceChildren();
 for(const proof of pending?.proofs||[]){
   const section=document.createElement('details'),title=document.createElement('summary');
   title.textContent='逐步排除星核 '+Orbit.letter(proof.k);section.append(title);
   const leaves=Orbit.proofLeaves(p,board,proof);
   leaves.forEach((leaf,i)=>drawProof(section,p,leaf,i+1,leaves.length));
   const link=document.createElement('a');link.className='proof-link';link.href=proofLink(p,board,proof.k);link.textContent='打开这份反证题纸 ↗';
   section.append(link);
   $('proofs').append(section);
 }
 $('palette').replaceChildren();
 for(let k=0;k<=p.cores.length;k++){
   const tool=k===p.cores.length?-1:k,btn=document.createElement('button');
   btn.textContent=tool<0?'擦除':Orbit.letter(tool);btn.setAttribute('aria-label',tool<0?'擦除':'星核 '+btn.textContent);btn.setAttribute('aria-pressed',tool===active);
   if(tool>=0)btn.style.background=swatches[tool%swatches.length];
   btn.onclick=()=>{active=tool;pending=null;render();$('palette').children[k].focus({preventScroll:true});say('当前工具',tool<0?'点一格，擦除整对标记。':'选择空格，绕 '+Orbit.letter(tool)+' 半转认领。');};
   $('palette').append(btn);
 }
 $('progress').textContent='已归属 '+board.filter(v=>v>=0).length+' / '+board.length;
 $('undo').disabled=!history.length;$('apply').hidden=!pending;
}
function load(){
 p=Levels[data.level];active=0;pending=null;won=false;
 const g=data.games[p.id];board=g&&validSave(g.board)?g.board.slice():Orbit.base(p);
 history=g&&Array.isArray(g.history)?g.history.filter(validSave).slice(-200):[];
 won=!!g?.won&&!Orbit.check(p,board);
 $('chartName').textContent='图 '+String(data.level+1).padStart(2,'0')+' ／ '+p.name;
 $('dimensions').textContent=p.w+' × '+p.h+'  ·  '+p.cores.length+' 核';$('level').value=data.level;$('paper').href='paper.html?id='+p.id;
 render();say(won?'已核验':'认领星核 '+Orbit.letter(active),won?'星图分区已完成。':'点格子认领一对领地。');store();
}
function commit(next){history.push(board.slice());if(history.length>200)history.shift();board=next;pending=null;won=false;store();render();}
function play(i){
 const seed=Orbit.base(p)[i];
 if(seed>=0&&active>=0){active=seed;pending=null;render();say('当前星核 '+Orbit.letter(seed),'已选中星核 '+Orbit.letter(seed)+'。点空格认领。');return;}
 const result=Orbit.move(p,board,i,active);
 if(result.error){pending=null;render();say('未更改',result.error);return;}
 commit(result.board);say(active<0?'擦除':'已认领',active<0?'格对已擦除。':Orbit.coord(p,i)+' 与 '+Orbit.coord(p,Orbit.partner(p,i,active))+' 已归属 '+Orbit.letter(active)+'。');
}
$('hint').onclick=()=>{
 const h=Orbit.hint(p,board);pending=h.kind==='forced'?h:null;render();
 say({forced:'强制对',conflict:'标记矛盾',open:'可分支',done:'已填满'}[h.kind],h.text,h.reasons);
};
$('apply').onclick=()=>{if(pending){const {i,k}=pending;active=k;play(i);}};
$('undo').onclick=()=>{if(history.length){board=history.pop();pending=null;won=false;store();render();say('已撤销','已恢复上一步的星图。');}};
$('submit').onclick=()=>{pending=null;const error=Orbit.check(p,board);won=!error;store();render();say(error?'待修正':'核验通过',error||'覆盖、半转与连通均通过。可选择下一幅星图。');};
$('restart').onclick=()=>{commit(Orbit.base(p));say('重新开始','已回到初始星图。可撤销本次重开。');};
Levels.forEach((l,i)=>{const o=document.createElement('option');o.value=i;o.textContent=String(i+1).padStart(2,'0')+' ／ '+l.name;$('level').append(o);});
$('level').onchange=()=>{data.level=Number($('level').value);load();};
load();
