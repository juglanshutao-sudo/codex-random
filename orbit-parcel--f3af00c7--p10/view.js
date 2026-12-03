'use strict';
const swatches=['#f0c49d','#b7d4c5','#cfbfd8','#e7d990','#a9cbda','#e6b0a4','#c5cd9b','#c0c1e4'];
function drawChart(box,p,a,onCell,highlight=[]){
  box.replaceChildren();box.style.setProperty('--w',p.w);box.style.setProperty('--h',p.h);
  const seeds=Orbit.base(p);
  for(let i=0;i<a.length;i++){
    const k=a[i],el=document.createElement(onCell?'button':'span');
    el.className='cell'+(highlight.includes(i)?' mark':'');
    if(k>=0){el.style.setProperty('--color',swatches[k%swatches.length]);el.textContent=Orbit.letter(k);}
    if(onCell){
      el.dataset.i=i;el.setAttribute('aria-label',Orbit.coord(p,i)+' '+(k<0?'空白':Orbit.letter(k))+(seeds[i]>=0?' 接触格':''));
      el.onclick=()=>onCell(i);el.onkeydown=e=>{
        const [x,y]=Orbit.xy(p,i);
        const next={ArrowLeft:x>0?i-1:i,ArrowRight:x<p.w-1?i+1:i,ArrowUp:y>0?i-p.w:i,ArrowDown:y<p.h-1?i+p.w:i};
        if(e.key in next){e.preventDefault();box.children[next[e.key]].focus();}
      };
    }
    box.append(el);
  }
  function label(cls,txt,x,y){
    const el=document.createElement('span');el.className=cls;el.textContent=txt;
    if(x!==null)el.style.left=x+'%';if(y!==null)el.style.top=y+'%';box.append(el);return el;
  }
  for(let x=0;x<p.w;x++)label('axis x',Orbit.letter(x),(x+.5)/p.w*100,null);
  for(let y=0;y<p.h;y++)label('axis y',y+1,null,(y+.5)/p.h*100);
  p.cores.forEach(([x,y],k)=>label('core',Orbit.letter(k),(x+1)/(2*p.w)*100,(y+1)/(2*p.h)*100).style.setProperty('--color',swatches[k%swatches.length]));
}

// Render the hypothetical board after replaying one complete refutation branch.
function drawProof(box,p,leaf,ordinal,total){
  const article=document.createElement('article');article.className='proof-leaf';
  if(total>1){
    const heading=document.createElement('h3');heading.textContent='分支 '+ordinal+' / '+total;article.append(heading);
  }
  const trail=document.createElement('ol');
  for(const step of leaf.steps){
    const li=document.createElement('li');li.textContent=step;trail.append(li);
  }
  article.append(trail);
  const grid=document.createElement('div');grid.className='chart witness';grid.setAttribute('aria-hidden','true');
  drawChart(grid,p,leaf.board,null,leaf.rootPair);
  const node=leaf.leaf;
  (node.island||[]).forEach(i=>grid.children[i].classList.add('island'));
  (node.walls||[]).forEach(i=>grid.children[i].classList.add('wall'));
  if(node.type==='blocked')grid.children[node.i].classList.add('impossible');
  const legend=document.createElement('p');legend.className='proof-key';
  legend.textContent=node.type==='cut'?'方框：假设格对　斜纹：被隔开的格　虚线：封路格':'方框：假设格对　×：无主格';
  const end=document.createElement('p');end.className='conclusion';end.textContent=leaf.conclusion;
  article.append(grid,legend,end);box.append(article);
}
function proofLink(p,board,k){
  const marks=board.map(owner=>owner<0?'.':Orbit.letter(owner)).join('');
  return 'proof.html?'+new URLSearchParams({id:p.id,marks,core:Orbit.letter(k)});
}
