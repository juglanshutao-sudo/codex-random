'use strict';
const E=PearlEngine, levels=PEARL_LEVELS, $=id=>document.getElementById(id);
const svgNS='http://www.w3.org/2000/svg', storageKey='tideline.pearl-circuit.v1';
const book={}, maxHistory=300; let current=0,mode=1,game,g,focusEdge=0,focusPearl=-1,note='',storageOK=true;
function unpack(raw){
  if(!raw||typeof raw!=='object')return;
  current=Number.isInteger(raw.current)&&levels[raw.current]?raw.current:0;
  for(const [i,p] of levels.entries()){
    const item=raw.games?.[i], len=2*p.n*(p.n-1);
    const valid=s=>Array.isArray(s)&&s.length===len&&s.every(v=>v===0||v===1||v===-1);
    if(!item||!valid(item.marks))continue;
    const safe=a=>Array.isArray(a)?a.slice(-maxHistory).filter(valid):[];
    book[i]={marks:item.marks,undo:safe(item.undo),redo:safe(item.redo),won:!!item.won};
  }
}
try{unpack(JSON.parse(localStorage.getItem(storageKey)));}catch{/* Fresh session on missing storage. */}
function save(){try{localStorage.setItem(storageKey,JSON.stringify({current,games:book}));}catch{storageOK=false;}}
function coord(v){return String.fromCharCode(65+v%g.n)+(1+Math.floor(v/g.n));}
function svg(tag,attrs){
  const e=document.createElementNS(svgNS,tag);
  Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,v));
  return e;
}
for(let i=0;i<22;i++){
  $('waves').append(svg('ellipse',{cx:-72,cy:380,rx:91+i*8,ry:82+i*8,transform:'rotate(-17 -72 380)'}));
  $('waves').append(svg('ellipse',{cx:662,cy:80,rx:95+i*7,ry:76+i*7,transform:'rotate(-39 662 80)'}));
}
const issues={
  branch:'A dot has more than two lines. Remove a branch.',
  'black-turn':'The path must turn at this black pearl.',
  'white-straight':'The path must run straight through this white pearl.',
  'black-neighbors':'A line turns too soon beside this black pearl.',
  'white-neighbors':'Both neighbors run straight. At least one must turn.'
};
function where(v){return [16+(v%g.n)*24,16+Math.floor(v/g.n)*24];}
function openLevel(index){
  current=(index+levels.length)%levels.length;
  const p=levels[current];g=E.model(p.n,p.clues);
  game=book[current]??={marks:g.edges.map(()=>0),undo:[],redo:[],won:false};
  note='';focusPearl=-1;focusEdge=0;
  $('edition').textContent='Puzzle '+String(current+1).padStart(2,'0')+' / '+String(levels.length).padStart(2,'0');
  $('puzzlename').textContent=p.title;$('level').textContent=p.tier;
  $('gridSize').textContent=p.n+' × '+p.n+' grid';
  $('platenum').textContent='PLATE '+String(current+1).padStart(2,'0');
  $('platesize').textContent=p.n+' × '+p.n;
  $('platelevel').textContent=p.title;
  $('pips').replaceChildren(...[0,1,2].map(i=>{const b=document.createElement('b');if(i<1+['Gentle','Moderate','Deep'].indexOf(p.tier))b.className='on';return b;}));
  buildTargets();render();save();
}
function buildTargets(){
  const midpoints=g.edges.map(([a,b])=>{
    const start=where(a),end=where(b);
    return [(start[0]+end[0])/2,(start[1]+end[1])/2];
  });
  const size=32+24*(g.n-1);
  const targets=g.edges.map(([a,b,d],i)=>{
    const e=document.createElement('button'),[x,y]=where(a);
    e.dataset.edge=i;e.className='edge';e.tabIndex=i===focusEdge?0:-1;
    const horizontal=d===1;
    e.style.cssText='left:'+((x+(horizontal?12:0))/size*100)+'%;top:'+((y+(horizontal?0:12))/size*100)+'%;width:'+(horizontal?17:13)/size*100+'%;height:'+(horizontal?13:17)/size*100+'%';
    e.addEventListener('click',()=>{focusEdge=i;edit(i,mode);});
    e.addEventListener('contextmenu',event=>{event.preventDefault();edit(i,-1);});
    e.addEventListener('focus',()=>{focusEdge=i;syncTab();});
    e.addEventListener('keydown',event=>{
      if(event.key.toLowerCase()==='x'){event.preventDefault();edit(i,-1);return;}
      const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowDown:[0,1],ArrowUp:[0,-1]}[event.key];
      if(!delta)return;
      event.preventDefault();$('keyHelp').hidden=false;
      const [x,y]=midpoints[i];
      // Horizontal edges and vertical edges occupy alternating midpoint rows.
      // Horizontal arrows stay in a row. Vertical arrows visit the nearest point
      // in the next row, keeping the entire staggered grid reachable.
      const targetY=y+delta[1]*12, targetX=x+delta[0]*24;
      let best=-1, nearest=Infinity;
      midpoints.forEach(([xx,yy],k)=>{
        if(yy!==targetY||(delta[0]&&xx!==targetX))return;
        const distance=Math.abs(xx-targetX);
        if(distance<nearest){best=k;nearest=distance;}
      });
      if(best>=0)$('targets').children[best].focus();
    });
    return e;
  });
  $('targets').replaceChildren(...targets);
}
function syncTab(){Array.from($('targets').children).forEach((e,i)=>e.tabIndex=i===focusEdge?0:-1);}
function commit(next){
  game.undo.push(game.marks);if(game.undo.length>maxHistory)game.undo.shift();
  game.marks=next;game.redo=[];afterEdit();
}
function afterEdit(){note='';focusPearl=-1;render();save();}
function edit(i,value){const next=game.marks.slice();next[i]=next[i]===value?0:value;commit(next);}
function history(from,to){
  if(!game[from].length)return;
  game[to].push(game.marks);game.marks=game[from].pop();afterEdit();
}
function setMode(newMode){mode=newMode;$('draw').setAttribute('aria-pressed',mode===1);$('cross').setAttribute('aria-pressed',mode===-1);$('moveHelp').textContent=mode===1?'Tap between dots to draw. Tap again to erase.':'Tap between dots to mark a forbidden edge. Tap again to erase.';}
function render(){
  const state=E.inspect(g,game.marks), size=32+24*(g.n-1), nodes=[];
  const add=(tag,attrs)=>nodes.push(svg(tag,attrs));
  $('surface').setAttribute('viewBox','0 0 '+size+' '+size);
  for(let k=0;k<g.n;k++){
    const pos=16+k*24, end=size-16;
    add('path',{d:'M16 '+pos+' H'+end+' M'+pos+' 16 V'+end,fill:'none',stroke:'#c5cfb9','stroke-width':.48});
    const top=svg('text',{x:pos,y:6.8,'text-anchor':'middle','font-family':'monospace','font-size':3.35,fill:'#5e715e'});top.textContent=String.fromCharCode(65+k);nodes.push(top);
    const left=svg('text',{x:5.6,y:pos+1.2,'text-anchor':'middle','font-family':'monospace','font-size':3.35,fill:'#5e715e'});left.textContent=k+1;nodes.push(left);
  }
  for(let v=0;v<g.count;v++){
    const [x,y]=where(v);add('circle',{cx:x,cy:y,r:1.2,fill:'#718a70'});
  }
  g.edges.forEach(([a,b],i)=>{
    const mark=game.marks[i],e=$('targets').children[i];
    e.setAttribute('aria-label',coord(a)+' to '+coord(b)+', '+(mark===1?'line':mark===-1?'marked X':'empty'));
    if(!mark)return;
    const [x,y]=where(a),[xx,yy]=where(b);
    if(mark===1)add('path',{d:'M'+x+' '+y+' L'+xx+' '+yy,stroke:'#278270','stroke-width':3.15,'stroke-linecap':'round'});
    else{const x0=(x+xx)/2,y0=(y+yy)/2,r=2.1;add('path',{d:'M'+(x0-r)+' '+(y0-r)+'l'+(2*r)+' '+(2*r)+'m0 '+(-2*r)+'l'+(-2*r)+' '+(2*r),stroke:'#99603d','stroke-width':.9,'stroke-linecap':'round'});}
  });
  for(let v=0;v<g.count;v++){
    const [x,y]=where(v),c=g.clues[v];
    if(v===focusPearl||v===state.problems[0]?.[0])add('circle',{cx:x,cy:y,r:7.5,fill:'none',stroke:'#a95a31','stroke-width':.85,'stroke-dasharray':'2 1'});
    if(c==='.')continue;
    add('circle',{cx:x,cy:y,r:4.6,fill:c==='W'?'#fbfcf0':'#234639',stroke:'#264437','stroke-width':.9});
    if(c==='B')add('circle',{cx:x-1.4,cy:y-1.4,r:.8,fill:'#92a791'});
  }
  $('surface').replaceChildren(...nodes);
  if(state.solved)game.won=true;
  const fault=state.problems[0];let message=note;
  if(state.solved)message='Loop complete. Every pearl is connected.';
  else if(fault)message=coord(fault[0])+' · '+issues[fault[1]];
  else if(!message&&state.closed)message='A loop is closed. All pearls and lines must belong to one loop.';
  if(!message)message=state.pearls.length+' of '+state.total+' pearls satisfy their rules.';
  $('feedback').className='feedback'+(state.solved?' win':fault||state.closed?' warn':'');
  $('feedback').textContent=message;$('undo').disabled=!game.undo.length;$('redo').disabled=!game.redo.length;
  $('restart').disabled=!game.marks.some(Boolean);
  $('progress').textContent=Object.values(book).filter(x=>x.won).length+' / '+levels.length+' puzzles solved'+(storageOK?'':' · Progress in this tab only');
  syncTab();
}
function hint(){
  const state=E.inspect(g,game.marks);
  if(state.solved||state.problems.length){render();return;}
  const unfinished=g.patterns.map(p=>p.involved[0]).filter(v=>!state.pearls.includes(v));
  const border=v=>v<g.n||v>=g.count-g.n||v%g.n===0||v%g.n===g.n-1;
  unfinished.sort((a,b)=>Number(border(b))-Number(border(a)));
  if(unfinished.length){
    const at=(unfinished.indexOf(focusPearl)+1)%unfinished.length;focusPearl=unfinished[at];
    note=coord(focusPearl)+' · '+(g.clues[focusPearl]==='B'?'Which turn leaves two clear steps in each direction?':'Which straight route leaves a neighboring dot free to turn?');
  } else note='Trace the endpoints. Can they meet without sealing off another path?';
  render();
}
$('draw').onclick=()=>setMode(1);$('cross').onclick=()=>setMode(-1);
$('undo').onclick=()=>history('undo','redo');$('redo').onclick=()=>history('redo','undo');$('hint').onclick=hint;
$('prev').onclick=()=>openLevel(current-1);$('next').onclick=()=>openLevel(current+1);
$('book').onclick=()=>{
  $('catalog').replaceChildren(...levels.map((p,i)=>{
    const b=document.createElement('button'),title=document.createElement('span'),info=document.createElement('small');
    title.textContent=String(i+1).padStart(2,'0')+'   '+p.title;
    const status=book[i]?.won?'Solved':book[i]?.marks.some(Boolean)?'In progress':p.tier;
    info.textContent=status+' · '+p.n+'×'+p.n;b.append(title,info);
    b.onclick=()=>{openLevel(i);$('library').close();};return b;
  }));
  $('library').showModal();
};
document.querySelector('.close').onclick=()=>$('library').close();
$('restart').onclick=()=>$('resetBox').showModal();$('cancel').onclick=()=>$('resetBox').close();
$('clear').onclick=()=>{commit(g.edges.map(()=>0));$('resetBox').close();};
document.addEventListener('keydown',event=>{
  if(document.querySelector('dialog[open]'))return;
  if(event.key.toLowerCase()==='z'&&(event.ctrlKey||event.metaKey)){
    event.preventDefault();event.shiftKey?history('redo','undo'):history('undo','redo');
  }
});
openLevel(current);
