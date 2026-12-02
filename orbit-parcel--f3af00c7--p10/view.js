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
