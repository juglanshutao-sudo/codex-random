'use strict';
// Both sheets keep their original viewport. Clipping the left surface exposes
// the registered right surface without stretching either drawing.
function openComparison(proofs,apply){
  const byId=id=>document.getElementById(id);
  const left=byId('left-proof'),right=byId('right-proof'),dialog=byId('comparator');
  for(const select of [left,right]){
    select.replaceChildren();
    proofs.forEach((w,i)=>select.add(new Option(String(i+1).padStart(2,'0')+' · '+w.title,String(i))));
  }
  left.value=String(proofs.length-2);
  right.value=String(proofs.length-1);
  let previous=[left.value,right.value];
  const picks=byId('ink-picks');
  picks.replaceChildren();
  for(let i=0;i<3;i++){
    const label=document.createElement('label');
    const check=document.createElement('input');check.type='checkbox';check.checked=true;
    check.setAttribute('aria-label','借用右版墨 '+(i+1));
    const name=document.createElement('span');name.textContent='墨 '+(i+1);
    const a=document.createElement('span'),b=document.createElement('span');
    a.className=b.className='compare-ink';
    const arrow=document.createElement('span');arrow.textContent='→';
    label.append(check,name,a,arrow,b);picks.append(label);
  }
  const slider=byId('wipe');
  slider.value=50;
  function wipe(){
    byId('overlay-paper').style.setProperty('--wipe',slider.value+'%');
    byId('split-position').textContent=slider.value+'%';
  }
  function redraw(){
    const a=proofs[Number(left.value)],b=proofs[Number(right.value)];
    byId('left-sheet').innerHTML=PressPrint.sheet(a,{id:'comparison-a'});
    byId('right-sheet').innerHTML=PressPrint.sheet(b,{id:'comparison-b'});
    const same=JSON.stringify(a.lines)===JSON.stringify(b.lines);
    byId('compare-geometry').textContent=(same?'相同线束':'不同线束')+' · 左版扫印 '+(100*a.scan).toFixed(1)+'% / 右版 '+(100*b.scan).toFixed(1)+'%';
    [...picks.children].forEach((label,i)=>{
      const samples=label.querySelectorAll('.compare-ink');
      [a.inks[i],b.inks[i]].forEach((c,k)=>{
        samples[k].style.setProperty('--ink',c);samples[k].textContent=c.toUpperCase();
      });
    });
    previous=[left.value,right.value];
  }
  left.onchange=()=>{if(left.value===right.value)right.value=previous[0];redraw();};
  right.onchange=()=>{if(right.value===left.value)left.value=previous[1];redraw();};
  slider.oninput=wipe;
  const bed=byId('overlay-paper');
  const usePointer=e=>{
    const box=bed.getBoundingClientRect();
    slider.value=Math.round(Math.max(0,Math.min(1,(e.clientX-box.left)/box.width))*100);wipe();
  };
  bed.onpointerdown=e=>{if(e.button!==0)return;bed.setPointerCapture(e.pointerId);usePointer(e);};
  bed.onpointermove=e=>{if(bed.hasPointerCapture(e.pointerId))usePointer(e);};
  byId('close-compare').onclick=()=>dialog.close();
  byId('remix').onclick=()=>{
    const draft=structuredClone(proofs[Number(left.value)]),donor=proofs[Number(right.value)];
    draft.inks=draft.inks.map((c,i)=>picks.children[i].querySelector('input').checked?donor.inks[i]:c);
    const chars=Array.from(draft.title);
    while(chars.join('').length>35)chars.pop();
    draft.title=chars.join('')+' · 借墨';
    dialog.close();apply(draft);
  };
  redraw();wipe();dialog.showModal();
}
