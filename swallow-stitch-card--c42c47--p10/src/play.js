const $=id=>document.getElementById(id);
const storeKey="swallow-card-v1";
let stored={};
try{stored=JSON.parse(localStorage.getItem(storeKey))||{}}catch{}
let cardIndex=CARDS.findIndex(c=>c.id===stored.current);
if(cardIndex<0)cardIndex=0;
const trails=new Map();
function describe(c,route){
  const used=route.slice(1).reduce((acc,v,i)=>{acc[i%2].add(edgeKey(route[i],v));return acc},[new Set(),new Set()]);
  const missing=c.lines.map((list,s)=>list.filter(([a,b])=>!used[s].has(edgeKey(a,b))));
  const side=(route.length-1)%2,tip=route.at(-1),done=missing.every(list=>!list.length);
  const next=done?[]:[...c.lines[side],...c.option[side]].filter(([a,b])=>(a===tip||b===tip)&&!used[side].has(edgeKey(a,b))).map(([a,b])=>a===tip?b:a);
  return {used,missing,side,tip,done,next};
}
for(const c of CARDS){
  let r=[c.start],previous=stored[c.id];
  if(Array.isArray(previous)&&previous[0]===c.start){
    for(const n of previous.slice(1)){if(!describe(c,r).next.includes(n))break;r.push(n)}
  }
  trails.set(c.id,r);
}
let cursor,face,message="";
function setup(){const r=trails.get(CARDS[cardIndex].id);cursor=r.length-1;face=cursor%2;message="";render()}
function persist(){try{localStorage.setItem(storeKey,JSON.stringify({current:CARDS[cardIndex].id,...Object.fromEntries(trails)}))}catch{}}
function move(n){
  const c=CARDS[cardIndex],r=trails.get(c.id),s=describe(c,r);
  if(cursor!==r.length-1)message="正在回看。先回到针尖再穿线。";
  else if(s.done)message="两面必走线均已完成。";
  else if(face!==s.side)message="这是翻看的另一面，先翻回针尖所在面。";
  else if(!s.next.includes(n))message="这一步不能穿。请沿本面尚未走过的线选孔。";
  else{r.push(n);cursor++;face=cursor%2;message="";persist()}
  render();
}
function render(){
  const c=CARDS[cardIndex],full=trails.get(c.id),r=full.slice(0,cursor+1),s=describe(c,r);
  const viewing=cursor<full.length-1,other=face!==s.side,total=c.lines.flat().length,left=s.missing.flat().length;
  document.body.style.setProperty("--ink",PAINT[face]);
  $("cards").innerHTML=CARDS.map((v,i)=>'<button data-card="'+i+'" aria-pressed="'+(i===cardIndex)+'">'+v.name+'<small>'+v.kind+'</small></button>').join("");
  $("edition").textContent='针样 '+String(cardIndex+1).padStart(2,'0')+' / '+c.name;
  $("title").textContent=face?c.back:c.front;
  $("face").textContent=SIDES[face]+(face?" · 枝":" · 羽");
  $("drawing").innerHTML=diagram(c,face,r,{interactive:true});
  $("indicator").textContent=viewing?'回看 · 第 '+cursor+' 针':s.done?'两面收针':other?'翻面观察':'针尖在'+SIDES[s.side];
  $("instruction").textContent=s.done?'已完成《'+c.name+'》':viewing?'当时停在 '+s.tip+' 孔':'当前 '+s.tip+' 孔';
  $("status").textContent=message||(viewing?'滑动针序查看其他针位。':s.done?'可翻面欣赏两幅线迹，或打开针序逐针回看。':other?'针尖留在'+SIDES[s.side]+'。看完这里，翻回去继续。':!s.next.length?'此处无线可走，仍有必走线。撤回一针再试。':cursor===0?c.caption+' 点下一孔开始。':'沿实线或虚线选下一孔。点选后自动翻面。');
  $("choices").innerHTML=(!viewing&&!other&&!s.done)?s.next.map(n=>'<button data-next="'+n+'">穿至 '+n+'</button>').join(""):"";
  $("flip").textContent=other?'翻回针尖面':'翻看另一面';
  $("undo").disabled=full.length<=1||viewing;
  $("count").textContent=(total-left)+' / '+total;
  $("bar").max=total;$("bar").value=total-left;
  $("missing").innerHTML=s.missing.map((list,i)=>'<p>'+SIDES[i]+' · '+(list.map(e=>e.join('–')).join('、')||'已齐')+'</p>').join("");
  $("trail").textContent=full.join(' → ');$("seek").max=full.length-1;$("seek").value=cursor;
  $("seek").disabled=full.length<2;$("live").disabled=!viewing;$("export").disabled=full.length<2;
}
$("cards").onclick=e=>{let b=e.target.closest('[data-card]');if(b){cardIndex=+b.dataset.card;setup();persist();$("cards").children[cardIndex].focus()}};
$("drawing").onclick=e=>{let g=e.target.closest('[data-hole]');if(g)move(+g.dataset.hole)};
$("drawing").onkeydown=e=>{let g=e.target.closest('[data-hole]');if(g&&(e.key==='Enter'||e.key===' ')){e.preventDefault();let n=+g.dataset.hole;move(n);$("drawing").querySelector('[data-hole="'+n+'"]').focus()}};
$("choices").onclick=e=>{if(e.target.dataset.next){move(+e.target.dataset.next);($("choices").querySelector('button')||$("flip")).focus()}};
$("flip").onclick=()=>{face=1-face;message="";render()};
$("undo").onclick=()=>{const r=trails.get(CARDS[cardIndex].id);if(r.length>1){r.pop();setup();persist()}};
$("seek").oninput=e=>{cursor=+e.target.value;face=cursor%2;message="";render()};
$("live").onclick=setup;
$("export").onclick=()=>{
  const c=CARDS[cardIndex],path=trails.get(c.id);
  const record={format:"swallow-stitch/1",card:c.id,path,stitches:path.slice(1).map((to,i)=>({side:SIDES[i%2],from:path[i],to})),remaining:describe(c,path).missing};
  const url=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:"application/json"}));
  let a=document.createElement('a');a.href=url;a.download=c.id+'-针序.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
};
setup();
