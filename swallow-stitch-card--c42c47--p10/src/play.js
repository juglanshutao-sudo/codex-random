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
function validPrefix(c,previous) {
  const path=[c.start];
  if(Array.isArray(previous) && previous[0]===c.start){
    for(const n of previous.slice(1)){
      if(!describe(c,path).next.includes(n))break;
      path.push(n);
    }
  }
  return path;
}
const shelves=new Map();
for(const c of CARDS){
  trails.set(c.id,validPrefix(c,stored[c.id]));
  const history=stored.shelves?.[c.id];
  shelves.set(c.id,Array.isArray(history)?history.filter(v=>Array.isArray(v?.path)&&v.path[0]===c.start&&validPrefix(c,v.path).length===v.path.length&&[0,1].includes(v.face)):[]);
}
let cursor,face,liveFace,message="",zoomed=true,lastView="";
function setup(openFace){
  const r=trails.get(CARDS[cardIndex].id);
  cursor=r.length-1;face=[0,1].includes(openFace)?openFace:cursor%2;
  liveFace=face;message="";render();
}
function persist(){
  try{localStorage.setItem(storeKey,JSON.stringify({current:CARDS[cardIndex].id,liveFace,shelves:Object.fromEntries(shelves),...Object.fromEntries(trails)}))}catch{}
}
function saveBranch(c){
  const path=trails.get(c.id),list=shelves.get(c.id);
  if(!list.some(v=>v.face===liveFace&&v.path.join("-")===path.join("-")))
    list.unshift({path:path.slice(),face:liveFace});
}
function junctions(c,path){
  const result=[];
  for(let i=0;i<path.length-1;i++){
    if(describe(c,path.slice(0,i+1)).next.length>1)result.push(i);
  }
  return result;
}
function seekTo(step){
  cursor=step;face=step%2;message="";
  if(step===trails.get(CARDS[cardIndex].id).length-1){liveFace=face;persist()}
  render();
}
function centerHole(){
  const c=CARDS[cardIndex],r=trails.get(c.id),box=$("drawing"),svg=box.querySelector("svg");
  if(!svg||!zoomed||!matchMedia("(max-width:720px)").matches)return;
  const [x,y]=physical(c,face,r[cursor]);
  box.scrollLeft=x*svg.clientWidth/600-box.clientWidth/2;
  box.scrollTop=y*svg.clientHeight/360-box.clientHeight/2;
}
function paperCode(c,path){return "Y"+(CARDS.indexOf(c)+1)+"/"+path.join("-")}
function move(n){
  const c=CARDS[cardIndex],r=trails.get(c.id),s=describe(c,r);
  if(cursor!==r.length-1)message="正在回看。选择“从这针另试”可在此续穿。";
  else if(s.done)message="两面必走线均已完成。";
  else if(face!==s.side)message="这是翻看的另一面，先翻回针尖所在面。";
  else if(!s.next.includes(n))message="这一步不能穿。请沿本面尚未走过的线选孔。";
  else{r.push(n);cursor++;face=cursor%2;liveFace=face;message="";persist()}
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
  $("drawing").classList.toggle("zoomed",zoomed);
  $("zoom").textContent=zoomed?"看全图":"放大孔图";$("zoom").setAttribute("aria-pressed",String(zoomed));
  $("locate").disabled=!zoomed;
  $("mapstate").textContent=(zoomed?"拖动看孔":"整张孔图")+" · 针尖 "+s.tip;
  const view=[c.id,face,cursor,zoomed,s.tip].join("/");
  if(view!==lastView){centerHole();lastView=view}
  $("indicator").textContent=viewing?'回看 · 第 '+cursor+' 针':s.done?'两面收针':other?'翻面观察':'针尖在'+SIDES[s.side];
  $("instruction").textContent=s.done?'已完成《'+c.name+'》':viewing?'当时停在 '+s.tip+' 孔':'当前 '+s.tip+' 孔';
  $("status").textContent=message||(viewing?'可从此针另试，原路线会留在分支记录。':s.done?'可翻面欣赏两幅线迹，或打开针序逐针回看。':other?'针尖留在'+SIDES[s.side]+'。看完这里，翻回去继续。':!s.next.length?'此处无线可走，仍有必走线。回看最近岔口，或撤一针。':cursor===0?c.caption+' 点下一孔开始。':'沿实线或虚线选下一孔。点选后自动翻面。');
  $("choices").innerHTML=(!viewing&&!other&&!s.done)?s.next.map(n=>'<button data-next="'+n+'">穿至 '+n+'</button>').join(""):"";
  $("flip").textContent=other?'翻回针尖面':'翻看另一面';
  $("undo").disabled=full.length<=1||viewing;
  $("count").textContent=(total-left)+' / '+total;
  $("bar").max=total;$("bar").value=total-left;
  $("missing").innerHTML=s.missing.map((list,i)=>'<p>'+SIDES[i]+' · '+(list.map(e=>e.join('–')).join('、')||'已齐')+'</p>').join("");
  $("trail").textContent=full.join(' → ');$("seek").max=full.length-1;$("seek").value=cursor;
  $("seek").disabled=full.length<2;$("live").disabled=!viewing;$("export").disabled=full.length<2;
  $("fork").hidden=!viewing;
  const forks=junctions(c,full);
  $("junction").hidden=viewing||s.done||s.next.length>0||!forks.length;
  $("junctions").innerHTML=forks.map(i=>'<button data-seek="'+i+'">岔口 · 第 '+i+' 针</button>').join("");
  const history=shelves.get(c.id);
  $("shelves").innerHTML=history.length?'<p>分支记录（选择可换回）</p><div>'+history.map((v,i)=>{
    const end=describe(c,v.path),label=end.done?'收针':end.next.length?'途中':'死路';
    return '<button data-restore="'+i+'">'+label+' · '+(v.path.length-1)+' 针 · 孔 '+end.tip+' · '+SIDES[v.face]+'</button>';
  }).join("")+'</div>':'';
  $("mycode").value=paperCode(c,r);
  $("forecast").innerHTML=s.done?'<p>两面必线已齐。</p>':!s.next.length?'<p>本面没有可走线。</p>':
    '<p>假设从 '+s.tip+' 孔再穿一针，针将出现在'+SIDES[1-s.side]+'。</p><ul>'+s.next.map(n=>{
      const ahead=describe(c,[...r,n]);
      return '<li>至 '+n+' 孔 · '+(ahead.done?'即收针':ahead.next.length?'可再至 '+ahead.next.join('、'):'该面无出口')+'</li>';
    }).join("")+'</ul><p>有出口时，后续仍需自己判断。</p>';

}
$("cards").onclick=e=>{let b=e.target.closest('[data-card]');if(b){cardIndex=+b.dataset.card;setup();persist();$("cards").children[cardIndex].focus()}};
$("drawing").onclick=e=>{let g=e.target.closest('[data-hole]');if(g)move(+g.dataset.hole)};
$("drawing").onkeydown=e=>{let g=e.target.closest('[data-hole]');if(g&&(e.key==='Enter'||e.key===' ')){e.preventDefault();let n=+g.dataset.hole;move(n);$("drawing").querySelector('[data-hole="'+n+'"]').focus()}};
$("choices").onclick=e=>{if(e.target.dataset.next){move(+e.target.dataset.next);($("choices").querySelector('button')||$("flip")).focus()}};
$("flip").onclick=()=>{face=1-face;if(cursor===trails.get(CARDS[cardIndex].id).length-1){liveFace=face;persist()}message="";render()};
$("undo").onclick=()=>{const r=trails.get(CARDS[cardIndex].id);if(r.length>1){r.pop();setup();persist()}};
$("seek").oninput=e=>seekTo(+e.target.value);
$("live").onclick=()=>setup(liveFace);
$("junction").onclick=()=>{
  const c=CARDS[cardIndex];
  $("journal").open=true;seekTo(junctions(c,trails.get(c.id)).at(-1));$("fork").focus();
};
$("junctions").onclick=e=>{if(e.target.dataset.seek!==undefined)seekTo(+e.target.dataset.seek)};
$("fork").onclick=()=>{
  const c=CARDS[cardIndex],r=trails.get(c.id);
  if(cursor>=r.length-1)return;
  saveBranch(c);trails.set(c.id,r.slice(0,cursor+1));setup();persist();
  ($("choices").querySelector("button")||$("flip")).focus();
};
$("shelves").onclick=e=>{
  if(e.target.dataset.restore===undefined)return;
  const c=CARDS[cardIndex],list=shelves.get(c.id),[target]=list.splice(+e.target.dataset.restore,1);
  saveBranch(c);trails.set(c.id,target.path.slice());setup(target.face);persist();
};
$("zoom").onclick=()=>{zoomed=!zoomed;render()};
$("locate").onclick=centerHole;
window.addEventListener("resize",centerHole);
$("readcode").onclick=()=>{
  const match=/^Y([123])\/(1(?:-\d{1,2}){0,30})$/i.exec($("incode").value.trim());
  if(!match){$("codeinfo").textContent="用 Y1、Y2 或 Y3 加 / 和孔号，孔号间用短横线。";return}
  const index=Number(match[1])-1,c=CARDS[index],path=match[2].split("-").map(Number),valid=validPrefix(c,path);
  if(valid.length!==path.length){$("codeinfo").textContent="第 "+valid.length+" 针不可走，仍保留当前针序。";return}
  if(trails.get(c.id).join("-")!==path.join("-")){
    if(cardIndex!==index)liveFace=(trails.get(c.id).length-1)%2;
    saveBranch(c);trails.set(c.id,path);
  }
  cardIndex=index;setup();persist();$("codeinfo").textContent="已接续《"+c.name+"》第 "+cursor+" 针。";
};
$("mycode").onclick=e=>e.target.select();
$("export").onclick=()=>{
  const c=CARDS[cardIndex],path=trails.get(c.id);
  const record={format:"swallow-stitch/1",card:c.id,path,stitches:path.slice(1).map((to,i)=>({side:SIDES[i%2],from:path[i],to})),remaining:describe(c,path).missing};
  const url=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:"application/json"}));
  let a=document.createElement('a');a.href=url;a.download=c.id+'-针序.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
};
setup(stored.liveFace);
