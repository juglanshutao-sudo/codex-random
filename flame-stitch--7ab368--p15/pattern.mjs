export const palettes=[
  ['#382E46','#713653','#AE4855','#DC765B','#EFA971','#F6D994','#8A926E','#506F64'],
  ['#283A50','#3E5878','#62789A','#91A5B9','#D5D6BD','#EBBF8E','#B47D74','#725B72'],
  ['#303A37','#48614D','#748557','#A5AA75','#DED099','#E7B19B','#BB7B75','#785659']
];
export const presets=[
  {name:'余烬山谷',width:40,height:32,span:4,origin:4,steps:[-2,-2,0,-2,-2,0,2,2,0,2,2,0],colors:palettes[0]},
  {name:'蓝湾层潮',width:42,height:30,span:5,origin:2,steps:[-1,-1,-2,-2,-2,0,2,2,2,1,1,0],colors:palettes[1]},
  {name:'苔地脊线',width:38,height:28,span:4,origin:7,steps:[0,-2,-1,-2,0,0,1,1,2,1,0],colors:palettes[2]}
];
const fail=(ok,text)=>{if(!ok)throw new Error(text)};
const whole=(v,min,max)=>Number.isInteger(v)&&v>=min&&v<=max;
export function normalize(input){
  fail(input && typeof input==='object' && !Array.isArray(input),'工程必须是一个对象');
  const {name,width,height,span,origin,steps,colors}=input;
  fail(typeof name==='string'&&name.trim().length>0&&name.length<=50&&!/[\x00-\x1f\x7f]/.test(name),'图名需为 1–50 个可打印字符');
  fail(whole(width,4,96)&&whole(height,4,96),'布边范围为 4–96 格');
  fail(whole(span,2,12)&&whole(origin,-96,96),'跨距为 2–12 格，母行孔位为 −96–96');
  fail(Array.isArray(steps)&&steps.length>=1&&steps.length<=48&&steps.every(n=>whole(n,-12,12)),'阶差需为 1–48 个 −12 至 12 的整数');
  fail(Array.isArray(colors)&&colors.length>=2&&colors.length<=12&&colors.every(s=>typeof s==='string'&&/^#[a-f\d]{6}$/i.test(s)),'色带需为 2–12 个六位十六进制颜色');
  return {name:name.trim(),width,height,span,origin,steps:[...steps],colors:colors.map(c=>c.toUpperCase())};
}
const mod=(n,d)=>((n%d)+d)%d;
export function compile(input){
  const p=normalize(input),stitches=[],counts=p.colors.map(()=>({stitches:0,front:0,clipped:0}));
  let y=p.origin;
  for(let col=0;col<p.width;col++){
    const low=Math.floor(-y/p.span),high=Math.ceil((p.height-y)/p.span);
    for(let band=low;band<high;band++){
      const start=Math.max(0,y+band*p.span),end=Math.min(p.height,y+(band+1)*p.span);
      if(start>=end)continue;
      const color=mod(band,p.colors.length), clipped=end-start!==p.span;
      stitches.push({id:stitches.length+1,col,band,start,end,color,clipped});
      const c=counts[color];c.stitches++;c.front+=end-start;c.clipped+=+clipped;
    }
    y+=p.steps[col%p.steps.length];
  }
  return {pattern:p,stitches,counts};
}
export function ledger(d){
  return ['id,column,band,start_hole,end_hole,thread,front_span,edge',...d.stitches.map(s=>[s.id,s.col,s.band,s.start,s.end,s.color+1,s.end-s.start,s.clipped?1:0].join(','))].join('\n')+'\n';
}
const escape=s=>s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'})[c]);
const marks=['●','+','×','◆','▲','■','○','/','☆','◇','□','・'];
export function drawing(d,{symbol=false,active=-1,print=false,done=new Set()}={}){
  const {pattern:p,stitches}=d,cell=12,dy=23;
  const baseW=46+p.width*cell,w=print?Math.max(340,baseW):baseW;
  const dx=33+(w-baseW)/2;
  const columns=Math.min(6,Math.floor((w-36)/52));
  const title=[...p.name];
  const charLimit=Math.max(8,Math.floor((w-36)/13));
  const titleLines=[];
  for(let i=0;i<title.length;i+=charLimit)titleLines.push(title.slice(i,i+charLimit).join(''));
  const titleY=dy+p.height*cell+22;
  const legendY=titleY+16*titleLines.length+21;
  const h=print?legendY+18*Math.ceil(p.colors.length/columns)+8:dy+p.height*cell+23;
  const result=[`<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${escape(p.name)} 针谱" viewBox="0 0 ${w} ${h}"><title>${escape(p.name)}</title><defs><pattern id="weft" width="12" height="12" patternUnits="userSpaceOnUse"><rect width="12" height="12" fill="#eee7d3"/><path d="M0 .5H12M.5 0V12" stroke="#ccc2a8" stroke-width="1"/><circle cx="6" cy="0" r="1.4" fill="#796e59"/></pattern></defs><rect width="100%" height="100%" fill="#f8f4e9"/><rect x="${dx}" y="${dy}" width="${p.width*cell}" height="${p.height*cell}" fill="url(#weft)"/>`];
  for(let x=0;x<p.width;x+=5)result.push(`<text x="${dx+(x+.5)*cell}" y="14" text-anchor="middle" font-family="monospace" font-size="9" fill="#635c49">${x}</text>`);
  for(let y=0;y<=p.height;y+=4)result.push(`<text x="${dx-7}" y="${dy+y*cell+3}" text-anchor="end" font-family="monospace" font-size="9" fill="#635c49">${y}</text>`);
  for(const s of stitches){
    const x=dx+(s.col+.5)*cell,y1=dy+s.start*cell+1,y2=dy+s.end*cell-1;
    const tint=symbol?'#ede6d5':p.colors[s.color];
    result.push(`<g data-id="${s.id}" stroke-linecap="round"><path d="M${x} ${y1+1}V${y2}" stroke="#7d7059" stroke-width="10.6"/><path d="M${x} ${y1+0.3}V${y2-.3}" stroke="${tint}" stroke-width="9.6"/>`);
    if(symbol)result.push(`<text x="${x}" y="${(y1+y2)/2+3}" font-size="8" text-anchor="middle" fill="#2b2d2a" font-family="sans-serif">${marks[s.color]}</text>`);
    else result.push(`<path d="M${x-2} ${y1+1}V${y2-.5}m4 0V${y1+1}" stroke="#fff" stroke-opacity=".22" stroke-width="1.3"/>`);
    if(done.has(s.id))result.push(`<path d="M${x-3} ${(y1+y2)/2}l2 2 4-5" fill="none" stroke="#fff" stroke-width="3.6"/><path d="M${x-3} ${(y1+y2)/2}l2 2 4-5" fill="none" stroke="#27392f" stroke-width="1.7"/>`);
    if(active===s.id)result.push(`<rect x="${x-6}" y="${y1-1}" width="12" height="${y2-y1+2}" fill="none" stroke="#172120" stroke-width="2.6"/>`);
    result.push('</g>');
  }
  if(print){
    titleLines.forEach((line,i)=>result.push(`<text x="18" y="${titleY+16*i}" font-family="sans-serif" font-size="12">${escape(line)}</text>`));
    result.push(`<text x="18" y="${titleY+16*titleLines.length}" font-family="sans-serif" font-size="10">${p.width} 列 × ${p.height} 格 · ${stitches.length} 针 · 列和孔从 0 开始</text>`);
    p.colors.forEach((c,i)=>{
      const x=18+(i%columns)*Math.floor((w-36)/columns),y=legendY+18*Math.floor(i/columns);
      result.push(`<rect x="${x}" y="${y-8}" width="8" height="8" fill="${c}"/><text x="${x+11}" y="${y}" font-size="8">T${i+1} ${marks[i]}</text>`);
    });
  }
  result.push('</svg>');return result.join('');
}
export function threadMark(i){return marks[i]}
