import {bounds,checkResolution,format} from './sheet.mjs';

const margin=5, gap=8;
// A cut extent subtracts two compensated coordinates; placing it and adding
// the margin introduces more rounding. Treat only binary roundoff as equality.
function exceeds(value, limit) {
  const rounding=4*Number.EPSILON*Math.max(1,Math.abs(value),Math.abs(limit));
  return value-limit>rounding;
}

function collides(a,b) {
  return exceeds(b.x+b.w+gap,a.x) && exceeds(a.x+a.w+gap,b.x)
      && exceeds(b.y+b.h+gap,a.y) && exceeds(a.y+a.h+gap,b.y);
}

function slotOnPage(page, orientations) {
  const placed=page.placements;
  const xs=[...new Set([margin,...placed.map(b=>b.x+b.w+gap)])].sort((a,b)=>a-b);
  const ys=[...new Set([margin,...placed.map(b=>b.y+b.h+gap)])].sort((a,b)=>a-b);
  for(const y of ys)for(const x of xs)for(const orientation of orientations){
    const candidate={x,y,...orientation};
    if(exceeds(x+candidate.w,page.width-margin) || exceeds(y+candidate.h,page.height-margin))continue;
    if(!placed.some(b=>collides(candidate,b)))return candidate;
  }
}

export function packStock(plan,width,height,allowRotation=true){
  if(![width,height].every(n=>Number.isFinite(n)&&n>=11&&n<=5000))
    throw new Error('Enter a stock width and height from 11 to 5000 mm.');
  const pages=[];
  const ordered=[...plan.panels].sort((a,b)=>b.length*b.extent-a.length*a.extent);
  for(const face of ordered){
    const orientations=[{w:face.length,h:face.extent,rotated:false}];
    if(allowRotation) orientations.push({w:face.extent,h:face.length,rotated:true});
    let slot,page;
    for(page of pages){
      slot=slotOnPage(page,orientations);
      if(slot)break;
    }
    if(!slot){
      page={width,height,panels:[],placements:[]};
      slot=slotOnPage(page,orientations);
      if(!slot)throw new Error(face.name+' needs '+format(face.length+2*margin)+' × '+format(face.extent+2*margin)+' mm of stock including the margins'+(allowRotation?' (either orientation).':'.'));
      pages.push(page);
    }
    // Move the cut geometry only. Assembly always uses the original nominal face.
    const cut=slot.rotated?face.cut.map(([x,y])=>[-y,x]):face.cut;
    const box=bounds(cut);
    const part={...face,cut,bounds:box,dx:slot.x-box.left,dy:slot.y-box.top,length:slot.w,extent:slot.h,rotated:slot.rotated};
    checkResolution(part);
    page.panels.push(part);
    page.placements.push(slot);
  }
  return pages.map(({width,height,panels})=>({width,height,panels}));
}
