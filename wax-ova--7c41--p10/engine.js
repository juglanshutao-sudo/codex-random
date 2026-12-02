/* All coordinates are normalized plate coordinates. Longitude wraps at both edges. */
(() => {
  'use strict';
  const W = 384, H = 192, N = W * H;
  const dyes = [
    ['骨白','Bone','#f6e6c6','○'], ['蜂蜜','Honey','#e7b353','◇'],
    ['朱砂','Madder','#c75632','△'], ['靛青','Indigo','#34545f','□'],
    ['桑墨','Mulberry','#382532','✳']
  ];
  const samples = [
    ['织日花冠','Solar corolla'],['潮羽','Tidal plume'],['菱穗','Diamond sheaf'],['空白蛋壳','Blank shell']
  ];
  const tau = 2*Math.PI;
  const wrap = v => v - Math.floor(v);
  function motif(u,v,kind) {
    if (kind === 3) return 0;
    const y = v*2-1, ay=Math.abs(y);
    const repeated = wrap(u*(kind===0?4:kind===1?6:8)+.5);
    const x=repeated*2-1, ax=Math.abs(x);
    // Polar caps and narrow bands have distinct silhouettes at high latitudes.
    if(ay>.88) return (ay>.954 || ax>.79) ? 1 : 2;
    if(ay>.845) return 4;
    if(ay>.82) return 0;
    if(ay>.57) {
      const t=(ay-.57)/.25;
      const a=wrap(u*(kind===0?20:24)+.5)*2-1;
      const d=Math.abs(a)+Math.abs(t-.5)*2;
      if(t<.09 || t>.91) return 1;
      if(d<.34) return 0;
      if(d<.72) return 2;
      if(d<.88) return 1;
      return 3;
    }
    if(ay>.545) return 4;
    if(ay>.523) return 1;
    if(kind===0) {
      const q=y*1.82, r=Math.hypot(x,q), a=Math.atan2(q,x);
      const petal=(1+Math.cos(a*8))*.5;
      const spoke=Math.abs(Math.sin(a*4));
      const cross=(1+Math.cos(a*4))*.5;
      if(r<.095) return 0;
      if(r<.14) return 2;
      if(r<.195) return 1;
      const tip=.48+.255*Math.pow(petal,.65);
      if(r<tip) {
        if(tip-r<.046) return 1;
        if(r>.35 && spoke<.10) return 0;
        if(r<.265+.09*petal) return 1;
        return cross>.5?2:0;
      }
      const diamond=ax+Math.abs(q);
      if(Math.abs(diamond-1.035)<.04) return 0;
      if(Math.abs(diamond-1.135)<.035) return 1;
      if(diamond>1.16) {
        const leaf=Math.pow((ax-.77)/.22,2)+Math.pow((Math.abs(q)-.72)/.14,2);
        if(leaf<1) return leaf>.64?1:2;
        return 3;
      }
      return 4;
    }
    if(kind===1) {
      const wave=.14*Math.sin(tau*repeated);
      const z=y-wave;
      if(Math.abs(z)<.026) return 0;
      const near=Math.abs(Math.abs(z)-(.08+.31*(1-ax)));
      if(near<.023) return 1;
      if(near<.062 && z*x<0) return 2;
      const feathers=wrap((y*.95+ax*.52)*6);
      if(Math.abs(z)<.37*(1-ax)+.10) return feathers<.2?0:3;
      return 4;
    }
    const z=ax+ay*2.18;
    if(z<.20) return 2;
    if(z<.29 || Math.abs(z-.94)<.045) return 0;
    if(z<.47 || Math.abs(z-.83)<.035) return 1;
    if(z<.66) return 3;
    if(z>1.36 && Math.abs(ax-ay*2)<.07) return 1;
    return 4;
  }
  function sample(id) {
    return Uint8Array.from({length:N},(_,i)=>motif((i%W+.5)/W,(Math.floor(i/W)+.5)/H,id));
  }
  function decompose(target) {
    const masks=Array.from({length:4},()=>new Uint8Array(N));
    const counts=[0,0,0,0,0];
    target.forEach((color,i)=>{ counts[color]++; if(color<4) masks[color][i]=1; });
    return {masks,counts};
  }
  function simulate(masks) {
    const active=new Uint8Array(N), shell=new Uint8Array(N), rounds=[];
    for(let k=0;k<4;k++) {
      for(let i=0;i<N;i++) {
        if(masks[k][i]) active[i]=1;
        if(!active[i]) shell[i]=k+1;
      }
      rounds.push({sealed:active.slice(),shell:shell.slice()});
    }
    return rounds;
  }
  function brush(target,u,v,radius,color) {
    const cy=v*H-.5, cx=wrap(u)*W-.5;
    const ry=radius, rx=radius/Math.max(.18,Math.sin(Math.PI*Math.max(0,Math.min(1,v))));
    const y0=Math.max(0,Math.floor(cy-ry)), y1=Math.min(H-1,Math.ceil(cy+ry));
    let changed=0;
    for(let y=y0;y<=y1;y++) {
      const half=rx*Math.sqrt(Math.max(0,1-((y-cy)/ry)**2));
      if(Math.abs(y-cy)>ry) continue;
      for(let x=Math.ceil(cx-half);x<=Math.floor(cx+half);x++) {
        const i=y*W+((x%W)+W)%W;
        if(target[i]!==color) {target[i]=color;changed++;}
      }
    }
    return changed;
  }
  function encode(target,specimen,turn) {
    let code='';
    for(let i=0;i<target.length;i+=8192) code+=String.fromCharCode(...target.subarray(i,i+8192));
    return {format:'wax-ova',version:1,width:W,height:H,specimen,turn,pixels:btoa(code)};
  }
  function decode(doc) {
    if(!doc || doc.format!=='wax-ova' || doc.version!==1 || doc.width!==W || doc.height!==H ||
       !Number.isInteger(doc.specimen)||doc.specimen<0||doc.specimen>=samples.length||
       !Number.isInteger(doc.turn)||doc.turn<0||doc.turn>360||typeof doc.pixels!=='string'||doc.pixels.length!==N*4/3) {
      throw Error('文件格式或尺寸不符');
    }
    const data=Uint8Array.from(atob(doc.pixels),ch=>ch.charCodeAt(0));
    if(data.length!==N || data.some(v=>v>4)) throw Error('色号超出范围');
    return {target:data,specimen:doc.specimen,turn:doc.turn};
  }
  // Draw one mark per horizontal run. Identical geometry for all four masks.
  function proof(masks,specimen,layer=-1,width=128) {
    const overview=layer===-1;
    if(!Number.isInteger(layer)||layer< -1||layer>3||!Number.isInteger(width)||width<48||width>(overview?128:240)) {
      throw RangeError('印样层号或毫米尺寸超出范围');
    }
    const height=width/2, patternScale=width/W;
    const layers=overview?[0,1,2,3]:[layer];
    const slots=layers.map(k=>{
      const m=masks[k];
      let runs='';
      for(let y=0;y<H;y++) for(let x=0;x<W;) {
        if(!m[y*W+x]) {x++;continue;}
        const start=x;
        while(x<W&&m[y*W+x]) x++;
        runs+='M'+start+' '+y+'h'+(x-start)+'v1h-'+(x-start)+'z';
      }
      const tx=overview?14+(k%2)*140+(128-width)/2:(297-width)/2;
      const ty=overview?29+Math.floor(k/2)*85+(64-height)/2:(210-height)/2;
      const marks=[[0,0],[width,0],[0,height],[width,height]].map(([x,y])=>{
        const dx=x?-1:1,dy=y?-1:1;
        return '<path d="M'+(x-3*dx)+' '+y+'h'+(2.5*dx)+' M'+x+' '+(y-3*dy)+'v'+(2.5*dy)+'"/>';
      }).join('');
      return '<g data-pass="'+(k+1)+'" transform="translate('+tx+' '+ty+')"><text y="-5" font-size="3.7">0'+(k+1)+'  /  Reserve '+dyes[k][1]+'  →  Dye '+dyes[k+1][1]+'</text><g fill="none" stroke="#252021" stroke-width=".22">'+marks+'<rect width="'+width+'" height="'+height+'" stroke-dasharray="1 .8"/></g><path transform="scale('+patternScale+')" fill="#211b20" d="'+runs+'"/></g>';
    });
    return '<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210"><style>@page{size:A4 landscape;margin:0}</style><title>Wax Ova — '+samples[specimen][1]+' registration proof</title><rect width="297" height="210" fill="white"/><g fill="#211b20" font-family="sans-serif"><text x="14" y="12" font-size="6">Wax Ova  /  '+samples[specimen][1]+'</text>'+slots.join('')+'<text x="14" y="190" font-size="3.4">Black = new wax only. Align corner marks. Left and right join at 0° longitude. North is up.</text><path d="M14 198h20m-20-1.3v2.6m20-2.6v2.6" fill="none" stroke="#211b20" stroke-width=".3"/><text x="37" y="199" font-size="3">20 mm at 100%  ·  A4 landscape  ·  '+width+' × '+height+' mm per flat chart</text></g></svg>';
  }
  const api={W,H,N,dyes,samples,wrap,sample,decompose,simulate,brush,encode,decode,proof};
  if(typeof module!=='undefined') module.exports=api;
  else window.Wax=api;
})();
