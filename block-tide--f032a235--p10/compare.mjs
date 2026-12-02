// Synchronize an unmarked impression with the live one, using the same reversible steps.
import {readPlate,record,step,PALETTES} from './core.mjs';
import {inkAt} from './print.mjs';

let source, control;

export function reference(p) {
  if(source!==p){
    source=p;
    control=readPlate({...record(p),generation:0,strikes:[]});
  }
  while(control.t!==p.t) step(control,Math.sign(p.t-control.t));
  return control;
}

export function compare(p,base) {
  let added=0,removed=0,left=p.w,top=p.h,right=-1,bottom=-1;
  for(let i=0;i<p.bits.length;i++){
    if(p.bits[i]===base.bits[i])continue;
    if(p.bits[i])added++;else removed++;
    const x=i%p.w,y=Math.floor(i/p.w);
    left=Math.min(left,x);right=Math.max(right,x);
    top=Math.min(top,y);bottom=Math.max(bottom,y);
  }
  return {added,removed,left,top,right,bottom};
}

// Draw each edition on the same coordinate window so cell positions stay comparable.
export function drawComparison(canvas,p,base,delta,mode) {
  const changed=delta.added+delta.removed>0;
  const x0=changed?Math.max(0,delta.left-3):0, y0=changed?Math.max(0,delta.top-3):0;
  const x1=changed?Math.min(p.w-1,delta.right+3):p.w-1;
  const y1=changed?Math.min(p.h-1,delta.bottom+3):p.h-1;
  canvas.width=x1-x0+1;canvas.height=y1-y0+1;
  const ctx=canvas.getContext('2d'),inks=PALETTES[p.ink];
  ctx.fillStyle=inks[0];ctx.fillRect(0,0,canvas.width,canvas.height);
  for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
    const i=y*p.w+x;
    if(mode==='delta'){
      if(p.bits[i]===base.bits[i])continue;
      ctx.fillStyle=p.bits[i]?'#9b3d26':'#275779';
    } else {
      if(!(mode==='base'?base:p).bits[i])continue;
      ctx.fillStyle=inks[inkAt(x,y,p)];
    }
    ctx.fillRect(x-x0,y-y0,1,1);
  }
  return [x0,y0,x1,y1];
}
