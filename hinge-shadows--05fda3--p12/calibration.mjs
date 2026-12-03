import {pose,projection} from './geometry.mjs';
import {nearLamp} from './optics.mjs';
const $=id=>document.getElementById(id);
const ceilTenth=n=>(Math.ceil(n*10)/10).toFixed(1);
function drawings(polygons){
  return polygons.map(rings=>{
    const d=rings.map(r=>r.map(([x,z],i)=>(i?'L':'M')+x.toFixed(3)+' '+(-z).toFixed(3)).join('')+'Z').join('');
    return '<path d="'+d+'" fill-rule="evenodd"/>';
  }).join('');
}
function plot(far,near){
  const points=[...far,...near].flat(2);
  const minX=Math.floor(Math.min(0,...points.map(p=>p[0])))-4;
  const maxX=Math.ceil(Math.max(0,...points.map(p=>p[0])))+4;
  const minY=Math.floor(Math.min(0,...points.map(p=>-p[1])))-4;
  const maxY=Math.ceil(Math.max(0,...points.map(p=>-p[1])))+4;
  const body='<path d="M'+minX+' 0H'+maxX+'M0 '+minY+'V'+maxY+'" stroke="#948c76" stroke-width=".35"/>'+
    '<g fill="#183436">'+drawings(near)+'</g><g fill="none" stroke="#f8e6c0" stroke-width="1.1">'+drawings(far)+'</g>'+
    '<g fill="none" stroke="#9b3d1b" stroke-width=".65" stroke-dasharray="1.7 .9">'+drawings(far)+'</g>'+
    '<g stroke="#9b3d1b" stroke-width=".5"><path d="M-2 0h4M0-2v4"/></g>';
  return {minX,minY,width:maxX-minX,height:maxY-minY,body};
}
export function calibrate(act,angles,D,S){
  const frames=pose(act.panels,angles);
  const sides=[0,1].map(axis=>{
    const near=nearLamp(frames,axis,D,S),far=projection(frames,axis);
    return {...near,...plot(far,near.polygons),title:axis?'乙灯 · 侧幕':'甲灯 · 正幕'};
  });
  const paperWidth=act.panels.reduce((sum,p)=>sum+p.width,0);
  $('calPaper').textContent=act.title+' · '+paperWidth+' mm 纸样，当前折角 '+angles.join('° / ')+'°。';
  $('calPlots').innerHTML=sides.map(s=>`<div class="cal-plot"><strong>${s.title}</strong>
  <svg viewBox="${s.minX} ${s.minY} ${s.width} ${s.height}" role="img" aria-label="${s.title}近灯与远光叠影">${s.body}</svg>
  <p>最大顶点偏移 ${s.maximum.toFixed(1)} mm<br>摆位偏差上限 ${ceilTenth(s.uncertainty)} mm</p></div>`).join('');
  $('calError').textContent='灯高 30 mm。上限按灯距、幕距各 ±5 mm 计算；实物半影和纸张回弹尚待测量。';
  return {act:act.title,angles:[...angles],D,S,sides,paperWidth};
}
export function downloadTrace(result){
  const {act,angles,D,S,sides,paperWidth}=result;
  const width=Math.ceil(Math.max(215,...sides.map(s=>s.width+24)));
  let y=35;
  const figures=sides.map(s=>{
    const top=y;
    y+=s.height+19;
    return `<text x="9" y="${top}" font-size="4">${s.title}　顶点最大偏移 ${s.maximum.toFixed(1)} mm　摆位误差界限 ≤ ${ceilTenth(s.uncertainty)} mm</text>
    <g transform="translate(${11-s.minX} ${top+4-s.minY})">${s.body}</g>`;
  }).join('');
  const height=Math.ceil(y+17);
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${width}mm" height="${height}mm" viewBox="0 0 ${width} ${height}"><title>${act} · 实际尺寸双灯叠影</title><rect width="100%" height="100%" fill="white"/>
  <g font-family="Noto Sans CJK SC, sans-serif" fill="#183436"><text x="9" y="10" font-size="5.5">${act} · 当前折屏叠影（1:1）</text>
  <text x="9" y="18" font-size="3.4">纸宽 ${paperWidth} mm　折角 ${angles.join('° / ')}°　灯距 ${D} mm　幕距 ${S} mm　灯高 30 mm</text>
  <text x="9" y="24" font-size="3.3">深墨为近灯，虚线为远光，十字为幕上桌面高原点。按实际大小打印，超出纸幅可分幅拼接。</text>
  ${figures}<path d="M10 ${y}h40m-40-2v4m40-4v4" stroke="#183436" fill="none" stroke-width=".35"/>
  <text x="53" y="${y+1}" font-size="3.5">40 mm 校准线</text><text x="9" y="${y+10}" font-size="3.3">误差界限仅涵盖 D、S 各 ±5 mm 的顶点偏移。灯高、折角固定，纸厚和半影未经实测。</text></g></svg>`;
  const url=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}));
  const a=document.createElement('a');a.href=url;a.download=act+'-D'+D+'-S'+S+'-实寸叠影.svg';
  a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
}
