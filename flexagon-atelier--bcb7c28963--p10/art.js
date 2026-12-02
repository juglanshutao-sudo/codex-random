"use strict";
const Art=(()=>{
  const M=FlexModel;
  const names=['花瓣','涟漪','星芒','轨道','线束'];
  const inks=[
    {name:'朱砂',bg:'#f16b43',fg:'#562b43',hi:'#ffcd87'},
    {name:'苔绿',bg:'#b7c986',fg:'#284f48',hi:'#f5e8a7'},
    {name:'紫陶',bg:'#715375',fg:'#eaa9b1',hi:'#f9dbac'},
    {name:'海蓝',bg:'#7fb6bc',fg:'#294e68',hi:'#f3db9f'},
    {name:'墨金',bg:'#f1ca75',fg:'#51414e',hi:'#fff0bc'},
    {name:'莓红',bg:'#d98692',fg:'#633347',hi:'#ffeea4'}
  ];
  const motifs=[
    (p)=>`<path d="M50 0 Q93 52 50 84 Q7 52 50 0Z" fill="${p.fg}"/><path d="M50 13 Q71 47 50 70 Q29 47 50 13Z" fill="${p.hi}"/><path d="M50 16 Q60 45 50 61 Q40 45 50 16Z" fill="${p.bg}"/><path d="M14 75 Q29 60 36 81 Q23 84 14 75ZM86 75 Q71 60 64 81 Q77 84 86 75Z" fill="${p.fg}"/> `,
    (p)=>`<g fill="none" stroke="${p.fg}" stroke-width="5">${[20,38,56,74,92].map(r=>`<circle cx="0" cy="86.6" r="${r}"/>`).join('')}</g><circle cx="67" cy="73" r="6" fill="${p.hi}"/>`,
    (p)=>`<path d="M50 0 L59 43 81 64 64 68 54 86.6 43 65 19 74 37 47Z" fill="${p.fg}"/><path d="M50 21 L54 48 64 57 51 55 43 65 46 44Z" fill="${p.hi}"/><circle cx="22" cy="77" r="3.5" fill="${p.hi}"/>`,
    (p)=>`<path d="M0 82 Q17 37 71 22" fill="none" stroke="${p.fg}" stroke-width="14"/><path d="M8 87 Q25 48 85 41" fill="none" stroke="${p.hi}" stroke-width="3"/><circle cx="59" cy="66" r="14" fill="${p.fg}"/><circle cx="56" cy="62" r="5" fill="${p.hi}"/>`,
    (p)=>`<g fill="none" stroke="${p.fg}" stroke-width="3">${[8,18,28,38,48,58,68].map(x=>`<path d="M50 0 Q${x} 62 ${x-12} 92"/>`).join('')}</g><path d="M49 75L58 64L64 78L55 84Z" fill="${p.hi}"/>`
  ];
  const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
  const ref=[[50,0],[100,86.60254],[0,86.60254]];
  // Affine map of the motif reference triangle to its three target corners.
  function matrix([p,q,r]){
    const a=(q[0]-r[0])/100,b=(q[1]-r[1])/100;
    const c=((q[0]+r[0])/2-p[0])/86.60254,d=((q[1]+r[1])/2-p[1])/86.60254;
    return `matrix(${[a,b,c,d,p[0]-50*a,p[1]-50*b].join(' ')})`;
  }
  function tile(item,verts,id){
    const p=inks[item.ink], rot=120*item.turn;
    return `<g transform="${matrix(verts)}"><defs><clipPath id="clip${id}"><path d="M50 0L100 86.60254H0Z"/></clipPath></defs><g clip-path="url(#clip${id})"><path fill="${p.bg}" d="M50 0L100 86.603H0Z"/><g transform="rotate(${rot} 50 57.735)">${motifs[item.motif](p)}${item.mark?`<text x="50" y="64" text-anchor="middle" fill="${p.fg}" stroke="${p.hi}" stroke-width="3" paint-order="stroke" font-family="sans-serif" font-weight="bold" font-size="16" ${Array.from(item.mark).length>3?'textLength="55" lengthAdjust="spacingAndGlyphs"':''}>${esc(item.mark)}</text>`:''}</g></g></g>`;
  }
  function hex(data,face,id,options={}){
    const center=[110,110],radius=97;
    const point=i=>[110+radius*Math.cos((i*60-120)*Math.PI/180),110+radius*Math.sin((i*60-120)*Math.PI/180)];
    // Point 0 to point 1 is the top sector. All face charts use clockwise order.
    const exposed=options.exposed||Array.from({length:6},(_,i)=>({slot:i,order:[0,1,2]}));
    let content='', outlines='',markers='';
    exposed.forEach((e,i)=>{
      const corners=[center,point(i),point(i+1)],coords=corners.map(p=>p.join(',')).join(' ');
      content+=tile(data.faces[face][e.slot],e.order.map(k=>corners[k]),id+i);
      const active=options.selected===e.slot;
      outlines+=`<polygon points="${coords}" fill="transparent" stroke="${active?'#fffbdc':'#352f3a'}" stroke-width="${active?2.4:.65}" ${options.interactive?`data-slot="${e.slot}" tabindex="0" role="button" aria-label="选择第 ${e.slot+1} 格" aria-pressed="${active}"`:''}/>`;
      if(active){
        const x=center[0]*.18+(corners[1][0]+corners[2][0])*.41;
        const y=center[1]*.18+(corners[1][1]+corners[2][1])*.41;
        markers+=`<g pointer-events="none" aria-hidden="true"><rect x="${x-10}" y="${y-6}" width="20" height="12" rx="2" fill="#203d35" stroke="#fff8da" stroke-width="1"/><text x="${x}" y="${y+3.5}" fill="#fff8da" text-anchor="middle" font-family="sans-serif" font-size="9">${'ABC'[face]}${e.slot+1}</text></g>`;
      }
      if(e.pinch){
        const [x,y]=point(i);
        markers+=`<g data-pinch-corner="${i}" aria-hidden="true"><circle cx="${x}" cy="${y}" r="5" fill="#fff8ce" stroke="#23473c" stroke-width="1.8"/><circle cx="${x}" cy="${y}" r="1.7" fill="#23473c"/></g>`;
      }
    });
    return `<svg viewBox="0 0 220 220" xmlns="http://www.w3.org/2000/svg" aria-label="${'ABC'[face]} 面图样">${content}${outlines}${markers}</svg>`;
  }
  function strip(data,side,id,ids=false){
    const length=40,h=length*M.H;
    const view=p=>[p[0]*length,(side==='R'?M.H-p[1]:p[1])*length];
    let result='';
    for(let n=1;n<=10;n++){
      const t=M.raw[n-1].map(view),p=t.map(v=>v.join(',')).join(' '),e=M.entry(n,side);
      if(e){
        result+=tile(data.faces[e.face][e.slot],e.vertices.map(i=>t[i]),id+n);
      }else{
        const x=t.reduce((a,v)=>a+v[0],0)/3,y=t.reduce((a,v)=>a+v[1],0)/3;
        result+=`<polygon points="${p}" fill="#ebe8da"/><text x="${x}" y="${y+1.2}" font-family="sans-serif" text-anchor="middle" font-size="4.2" fill="#242c28">GLUE</text>`;
      }
      result+=`<polygon points="${p}" fill="none" stroke="#493e43" stroke-width=".28" stroke-dasharray="1 .7"/>`;
      if(ids&&e){
        const x=t.reduce((a,v)=>a+v[0],0)/3,y=t.reduce((a,v)=>a+v[1],0)/3;
        result+=`<rect x="${x-4}" y="${y-2.6}" width="8" height="5.2" rx="1" fill="#fff8e8"/><text x="${x}" y="${y+1.25}" font-family="sans-serif" font-size="3.6" text-anchor="middle" fill="#20241f">${'ABC'[e.face]}${e.slot+1}</text>`;
      }
    }
    const ring=[M.raw[0][0],M.raw[0][1],M.raw[9][2],M.raw[9][1]].map(view);
    result+=`<polygon points="${ring.map(p=>p.join(',')).join(' ')}" fill="none" stroke="#38302c" stroke-width=".45"/>`;
    return result;
  }
  // Project a flat folding stage into a fixed diagram frame. Later layers
  // cover earlier ones; at the closing seam the tail passes below leaf 1.
  function foldDiagram(stage){
    const hinges=[3,6,9].slice(0,stage);
    const next=[3,6,9][stage];
    const state=M.fold(hinges);
    const coords=state.leaves.flat();
    const xs=coords.map(p=>p[0]),ys=coords.map(p=>p[1]);
    const left=Math.min(...xs),right=Math.max(...xs),upper=Math.min(...ys),lower=Math.max(...ys);
    const scale=Math.min(108/(right-left),62/(lower-upper));
    const xy=([x,y])=>[60+(x-(left+right)/2)*scale,35+(y-(upper+lower)/2)*scale];
    const order=stage>=2?[9,10,1,2,3,4,5,6,7,8]:[1,2,3,4,5,6,7,8,9,10];
    let drawing='';
    for(const n of order){
      const t=state.leaves[n-1].map(xy),side=state.faceUp[n-1];
      const x=t.reduce((a,p)=>a+p[0],0)/3,y=t.reduce((a,p)=>a+p[1],0)/3;
      drawing+=`<g data-leaf="${n}" data-side="${side}"><polygon points="${t.map(p=>p.join(',')).join(' ')}" fill="${side==='F'?'#e5eacf':'#cfb3a0'}" stroke="#334b40" stroke-width=".75"/><text x="${x}" y="${y+2}" text-anchor="middle" fill="#1d382e" font-size="6.2" font-family="sans-serif">${n}</text></g>`;
    }
    if(next){
      const [a,b]=state.leaves[next-1].slice(1).map(xy);
      drawing+=`<path data-hinge="${next}" d="M${a}L${b}" stroke="#fff8d5" stroke-width="3"/><path d="M${a}L${b}" stroke="#8a2c1f" stroke-width="1.8" stroke-dasharray="3 1.2"/>`;
    }
    return drawing;
  }
  function sheet(data,ids=false){
    const x=38.5,y=58,h=40*M.H,mid=y+h;
    const label=(px,py,txt,size=3.6)=>`<text x="${px}" y="${py}" font-size="${size}">${esc(txt)}</text>`;
    const measure=document.createElement('canvas').getContext('2d');
    measure.font='8px sans-serif';
    const titleWidth=Math.min(265,Math.max(1,measure.measureText(data.name).width));
    const title=`<text x="14" y="29" font-size="8" textLength="${titleWidth}" lengthAdjust="spacingAndGlyphs">${esc(data.name)}</text>`;
    const nums=(baseline)=>Array.from({length:10},(_,i)=>label(x+20*(i+1)-1.2,baseline,String(i+1),3)).join('');
    return `<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210"><title>${esc(data.name)} · Fold Atelier</title><rect width="297" height="210" fill="white"/><g font-family="sans-serif" fill="#292b2b">${label(14,15,'FOLD ATELIER   /   TRIHEXAFLEXAGON',4.2)}${title}${label(14,39,'A4 横向单面打印 · 比例 100% · 三角边长 40 mm',3.8)}${nums(y-3)}${nums(y+2*h+5)}<g transform="translate(${x} ${y})">${strip(data,'F','pf',ids)}</g><g transform="translate(${x} ${mid})">${strip(data,'R','pr',ids)}</g><path d="M${x} ${mid}h200" stroke="#fff" stroke-width=".7"/><path d="M${x} ${mid}h200" stroke="#3f3b3d" stroke-width=".35" stroke-dasharray="2 1"/>${label(9,mid+1.3,'FOLD',3)}${label(264,mid+1.3,'FOLD',3)}${label(14,146,'1    沿两行整体的外轮廓剪下。沿水平中线向后对折，两层白面相贴。')}${label(14,154,'2    粘牢两层，晾干。将九条斜折痕正反各压一次，再摊平。')}${label(14,162,'3    正面朝上，1 在左。沿 3|4 将 4 至 10 向上覆到 3，再沿 6|7 将尾段向上覆到 6。')}${label(14,170,'4    将 9 穿到 1 下面。将 10 覆到 9 和 1 之间，使两个 GLUE 面相贴并粘牢。')}${label(14,178,'5    捏起三个间隔的角，从中心轻轻打开。遇阻时换另一组三个角。')}<svg data-stage="1" x="156" y="140" width="39" height="34" viewBox="0 0 120 70">${foldDiagram(1)}</svg><svg data-stage="2" x="196" y="140" width="39" height="34" viewBox="0 0 120 70">${foldDiagram(2)}</svg>${label(158,176,'折完 3|4',3.2)}${label(198,176,'折完 6|7',3.2)}${label(157,182,'虚线 ＝ 下一折的铰链',3)}${label(14,193,'核对  /  成品正面 A · 背面 B · 藏面 C',3.5)}<path id="gauge-y" d="M244 147 H247 V187 H244" fill="none" stroke="#222" stroke-width=".4"/><path id="gauge-x" d="M247 190 V187 H287 V190" fill="none" stroke="#222" stroke-width=".4"/>${label(250,157,'纵向',3.3)}${label(250,163,'40 mm',3.3)}${label(252,198,'横向 40 mm',3.3)}</g></svg>`;
  }
  return {inks,names,ref,esc,tile,hex,strip,sheet,foldDiagram};
})();
