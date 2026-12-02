import {design} from './joints.mjs';

export const defaults = {width:120,depth:80,height:55,thickness:3,kerf:0.15,fingers:7};
export const format = value => Number(value.toFixed(3)).toString();
export const codes = {Lid:'A1',Base:'A2',Front:'B1',Back:'B2',Left:'C1',Right:'C2'};
export function bounds(points) {
  const x=points.map(p=>p[0]), y=points.map(p=>p[1]);
  return {left:Math.min(...x),top:Math.min(...y),right:Math.max(...x),bottom:Math.max(...y)};
}
export function sheet(settings) {
  const faces = design(settings);
  const columns = [['Lid','Base'],['Front','Back'],['Left','Right']];
  const gap=8, margin=5;
  const rows = [0,0];
  const columnsWidth=columns.map(names=>{
    const face=faces.find(p=>p.name===names[0]);
    const box=bounds(face.cut);
    names.forEach((_,i)=>rows[i]=Math.max(rows[i],box.bottom-box.top));
    return box.right-box.left;
  });
  let nextX=margin;
  const panels=columns.flatMap((names,c)=>{
    const x=nextX;
    nextX+=columnsWidth[c]+gap;
    return names.map((name,r)=>{
      const face=faces.find(p=>p.name===name), box=bounds(face.cut);
      const length=box.right-box.left, height=box.bottom-box.top;
      const y=margin+(r?rows[0]+gap:0)+(rows[r]-height)/2;
      return {...face, bounds:box, dx:x-box.left, dy:y-box.top, length, extent:height};
    });
  });
  panels.forEach(checkResolution);
  return {panels, width:nextX-gap+margin,height:rows[0]+rows[1]+gap+margin*2};
}
// Many SVG viewers store path data in 32-bit coordinates. Protect the
// submitted contour against a collapsed feature after placement on the sheet.
export function checkResolution(panel) {
  const coords=panel.cut.map(([x,y])=>[Math.fround(x+panel.dx),Math.fround(y+panel.dy)]);
  if(coords.some(([x,y],i)=>{
    const next=coords[(i+1)%coords.length];
    return x===next[0] && y===next[1];
  })) throw new Error('A compensated feature is too narrow at this drawing scale. Reduce kerf or the segment count.');
}
export function path(points,dx=0,dy=0) {
  return points.map(([x,y],i)=>(i?'L':'M')+String(x+dx)+' '+String(y+dy)).join(' ')+' Z';
}
export function exportSVG(plan) {
  const w=String(plan.width), h=String(plan.height);
  const shapes=plan.panels.map(p=>'  <path id="'+p.name.toLowerCase()+'" d="'+path(p.cut,p.dx,p.dy)+'"/>').join('\n');
  return '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'mm" height="'+h+'mm" viewBox="0 0 '+w+' '+h+'">\n<title>KerfNest box cut sheet</title>\n<g fill="none" stroke="#000" stroke-width="0.05" stroke-linejoin="miter">\n'+shapes+'\n</g>\n</svg>\n';
}
