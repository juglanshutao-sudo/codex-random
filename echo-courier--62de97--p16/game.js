const {chapters,simulate,apply,fresh,valid,open}=Courier;
const $=id=>document.getElementById(id);
const glyph={U:"↑",D:"↓",L:"←",R:"→",W:"·"},key="echo-courier.1";
let disk={unlocked:0,routes:{},best:{}},s=fresh(),view=0,message="",canSave=true;
try {
  const v=JSON.parse(localStorage.getItem(key));
  if(v&&Number.isInteger(v.unlocked)&&v.unlocked>=0&&v.unlocked<chapters.length){
    disk.unlocked=v.unlocked;
    for(let i=0;i<=disk.unlocked;i++){
      if(valid(v.routes?.[i])&&v.routes[i].chapter===i)disk.routes[i]=v.routes[i];
      const b=v.best?.[i];
      if(valid(b)&&b.chapter===i&&simulate(chapters[i],b.tapes,b.live).won)disk.best[i]=b;
    }
    s=disk.routes[v.selected]||fresh();
  }
} catch {canSave=false;}
view=s.live.length;
function total(a){return a.tapes.reduce((n,t)=>n+t.length,a.live.length);}
function save(){
  disk.routes[s.chapter]=s; disk.selected=s.chapter;
  try{localStorage.setItem(key,JSON.stringify(disk));}catch{canSave=false;}
}
function change(act){
  if(view<s.live.length){view=s.live.length;message="Back at the live turn.";render();return;}
  const next=apply(s,act);if(next===s)return;
  s=next;view=s.live.length;message="";
  const l=chapters[s.chapter], r=simulate(l,s.tapes,s.live);
  if(r.won){
    const best=disk.best[s.chapter];if(!best||total(s)<total(best))disk.best[s.chapter]=s;
    disk.unlocked=Math.max(disk.unlocked,Math.min(chapters.length-1,s.chapter+1));
  }else if(act==="record"){message="Echo sealed. All couriers return to the entry.";}
  save();render();
}
function select(i){if(i>disk.unlocked)return;s=disk.routes[i]||fresh(i);view=s.live.length;message="";save();render();}
function draw(l,r){
  const c=$("map"),ctx=c.getContext("2d"), w=c.clientWidth,h=c.clientHeight;
  const dpr=Math.min(devicePixelRatio||1,2);
  if(c.width!==Math.round(w*dpr)||c.height!==Math.round(h*dpr)){c.width=Math.round(w*dpr);c.height=Math.round(h*dpr);}
  if(!w||!h)return;
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.fillStyle="#e4e4ce";ctx.fillRect(0,0,w,h);
  for(let y=8;y<h;y+=12)for(let x=8;x<w;x+=12){ctx.fillStyle="#bfc6af";ctx.fillRect(x,y,1,1);}
  const cols=l.rows[0].length, rows=l.rows.length, sz=Math.min((w-24)/cols,(h-24)/rows,64);
  const ox=(w-cols*sz)/2,oy=(h-rows*sz)/2;
  ctx.save();ctx.translate(ox,oy);ctx.scale(sz,sz);
  function rect(x,y,a,b,color){ctx.fillStyle=color;ctx.fillRect(x,y,a,b);}
  function path(points,color,width=.035){
    ctx.beginPath();ctx.moveTo(...points[0]);for(const p of points.slice(1))ctx.lineTo(...p);
    ctx.lineWidth=width;ctx.strokeStyle=color;ctx.stroke();
  }
  function circle(x,y,radius,color){ctx.fillStyle=color;ctx.beginPath();ctx.arc(x,y,radius,0,Math.PI*2);ctx.fill();}
  function label(t,x,y,color,size=.27){ctx.fillStyle=color;ctx.font="bold "+size+"px monospace";ctx.textAlign="center";ctx.fillText(t,x,y);}
  for(const [y,row] of l.rows.entries())for(const [x,t] of [...row].entries()){
    ctx.save();ctx.translate(x,y);
    if(t==="#"){
      const adj=[[-1,0],[1,0],[0,-1],[0,1]].some(([dx,dy])=>l.rows[y+dy]?.[x+dx]&&l.rows[y+dy][x+dx]!=="#");
      if(adj){
        rect(.015,.105,.97,.84,"#627566");rect(.015,.05,.97,.80,"#a6b39a");
        path([[.1,.14],[.89,.14],[.89,.74]],"#d6dcc4",.025);
        path([[.12,.38],[.77,.38]],"#899b83",.035);path([[.23,.49],[.73,.49]],"#899b83",.025);
      }
    }else{
      rect(.012,.08,.976,.89,"#a4a990");rect(.015,.035,.97,.87,(x+y)%2?"#f9efd4":"#f3e7cb");
      if("abc".includes(t)){
        const ink=r.on.has(t)?"#28664e":"#84633d";
        rect(.17,.24,.66,.52,ink);rect(.23,.30,.54,.39,"#e8d5a2");label(t.toUpperCase(),.5,.58,ink,.32);
      }else if("ABCX".includes(t)){
        const yes=open(t,r.on), ink=yes?"#458167":"#93503b";
        rect(.075,.10,.10,.69,ink);rect(.825,.10,.10,.69,ink);
        if(!yes){for(let yy=.2;yy<.79;yy+=.19)rect(.16,yy,.69,.08,ink);}
        rect(.29,.02,.42,.26,ink);label(t==="X"?"AB":t,.5,.22,"#fff7d8",.22);
      }else if(t==="D"){
        rect(.15,.22,.70,.48,"#284f40");path([[.17,.24],[.5,.48],[.83,.24]],"#f8e6c0",.05);
        rect(.23,.71,.53,.05,"#b57a49");
      }else if(t==="S"){path([[.17,.77],[.83,.77]],"#a98354",.05);}
    }
    ctx.restore();
  }
  const groups=new Map();
  r.pos.forEach(([x,y],i)=>{const k=[x,y].join();if(!groups.has(k))groups.set(k,[]);groups.get(k).push(i);});
  groups.forEach((ids,k)=>{
    const [x,y]=k.split(",").map(Number);
    ids.forEach((id,n)=>{
      ctx.save();ctx.translate(x+.5+(n-(ids.length-1)/2)*.15,y+.56-(ids.length>1&&n===0?.08:0));
      if(id===r.pos.length-1){
        circle(.02,.20,.18,"#96856a");rect(-.155,-.07,.32,.28,"#b84b32");rect(-.12,.18,.08,.12,"#374a3e");rect(.05,.18,.08,.12,"#374a3e");
        circle(0,-.18,.13,"#d3a481");rect(-.16,-.32,.29,.10,"#873b2c");rect(-.16,-.23,.35,.045,"#73352b");
        path([[-.12,-.05],[.09,.10]],"#ecc99c",.05);rect(.03,.025,.16,.14,"#f8db9e");
      }else{
        circle(0,-.14,.13,"#376e61");rect(-.16,-.01,.32,.26,"#376e61");label(String(id+1),0,.19,"#fff0ca",.21);
      }
      ctx.restore();
    });
  });
  ctx.restore();
  c.setAttribute("aria-label",l.name+". Courier at column "+(r.pos.at(-1)[0]+1)+", row "+(r.pos.at(-1)[1]+1)+". Held switches: "+([...r.on].join(", ")||"none"));
}
function render(){
  const l=chapters[s.chapter],r=simulate(l,s.tapes,s.live.slice(0,view)), isPast=view<s.live.length;
  const won=simulate(l,s.tapes,s.live).won;
  $("chapters").replaceChildren(...chapters.map((c,i)=>{const o=new Option((i+1)+". "+c.name,i);o.disabled=i>disk.unlocked;o.selected=i===s.chapter;return o;}));
  $("name").textContent=l.name;$("file").textContent="ROUTE "+String(s.chapter+1).padStart(2,"0")+" / 04";$("instruction").textContent=l.hint;
  $("tapes").replaceChildren(...[...s.tapes,s.live].map((t,i)=>{
    const d=document.createElement("div"),head=document.createElement("b"),marks=document.createElement("span"),live=i===s.tapes.length;
    d.className="tape"+(live?" live":"");head.textContent=live?"LIVE TAPE · "+s.live.length+"/"+l.cap:"ECHO "+(i+1)+" · "+t.length+" STEPS";
    marks.className="marks";marks.textContent=[...t].map(a=>glyph[a]).join("")||(s.tapes.length?"Start your next route":"Ready to walk");d.append(head,marks);return d;
  }));
  $("scrub").max=s.live.length;$("scrub").value=view;$("scrub").disabled=!s.live.length;$("turn").textContent=view+" / "+s.live.length;
  $("record").disabled=!s.live.length||s.tapes.length===l.slots||won||isPast;$("undo").disabled=(!s.live.length&&!s.tapes.length)||isPast;
  document.querySelectorAll("[data-act]").forEach(b=>b.disabled=won||s.live.length===l.cap||isPast);
  $("next").hidden=!won||s.chapter===chapters.length-1;$("recall").hidden=!disk.best[s.chapter]||won;
  $("note").textContent=isPast?"Inspecting a past turn. Slide to the end to resume.":won?(s.chapter===3?"All four letters delivered. ":"Delivered. ")+"Total "+total(s)+" steps · best "+total(disk.best[s.chapter]||s)+".":message||(!canSave?"Browser storage unavailable. This run is temporary.":s.live.length===l.cap?"Tape full. Record, undo or restart.":r.blocked?"Blocked. Your echoes still advanced one turn.":s.tapes.length?"Echoes in play: "+s.tapes.length+" / "+l.slots+".":"Arrow keys or buttons to move. Space to wait.");
  draw(l,r);
}
$("chapters").onchange=e=>select(Number(e.target.value));
$("record").onclick=()=>change("record");$("undo").onclick=()=>change("undo");
$("next").onclick=()=>select(s.chapter+1);$("scrub").oninput=e=>{view=Number(e.target.value);render();};
$("reset").onclick=()=>{if(confirm("Clear this route's current tapes? Your best delivery stays in the archive.")){s=fresh(s.chapter);view=0;message="Route cleared.";save();render();}};
$("recall").onclick=()=>{if(confirm("Replace the current route with your best delivery?")){s=disk.best[s.chapter];view=s.live.length;message="Best delivery restored.";save();render();}};
document.querySelectorAll("[data-act]").forEach(b=>b.onclick=()=>change(b.dataset.act));
document.addEventListener("keydown",e=>{
  if(e.altKey||e.ctrlKey||e.metaKey||["INPUT","SELECT","SUMMARY"].includes(e.target.tagName)||(e.code==="Space"&&e.target.tagName==="BUTTON"))return;
  const a={ArrowUp:"U",ArrowDown:"D",ArrowLeft:"L",ArrowRight:"R",Space:"W",KeyR:"record",KeyZ:"undo"}[e.code];
  if(a){e.preventDefault();if(!e.repeat)change(a);}
});
new ResizeObserver(()=>{const l=chapters[s.chapter];draw(l,simulate(l,s.tapes,s.live.slice(0,view)));}).observe($("map"));
render();
