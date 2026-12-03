/* Rendering shares millimetre coordinates with the geometry engine. */
const Drawing = (() => {
  const f=v=>Number(v.toFixed(6));
  const pts=p=>p.map(a=>a.map(f).join(',')).join(' ');
  const midpoint=(a,b,r=.5)=>a.map((v,i)=>v*(1-r)+b[i]*r);
  const line=(a,b,style='',id='')=>'<line '+id+' x1="'+f(a[0])+'" y1="'+f(a[1])+'" x2="'+f(b[0])+'" y2="'+f(b[1])+'" '+style+'/>';
  const label=(a,s,size,ink,anchor='middle')=>'<text x="'+f(a[0])+'" y="'+f(a[1])+'" text-anchor="'+anchor+'" dominant-baseline="middle" font-family="monospace" font-size="'+size+'" fill="'+ink+'">'+s+'</text>';
  const polygon=(p,attrs)=>'<polygon points="'+pts(p)+'" '+attrs+'/>';
  const polyline=(p,attrs)=>'<polyline points="'+pts(p)+'" fill="none" '+attrs+'/>';
  function specs(p){
    return ['D='+p.D+' d='+p.d+' H='+p.h+' N='+p.n,
      'X='+p.dx+' Y='+p.dy+' A='+p.angle+'° T='+p.tab+' mm'];
  }
  function body(m,selected=null,screenScale=1){
    const screen=selected!==null,n=m.p.n, B=m.bottom,U=m.upper;
    const pen=screen?'#dfecdf':'#131c20',seam=screen?'#ffcc69':'#8a4200';
    const fill=screen?'#234d52':'none',fold=screen?'#acc8b8':'#445c5b', diag=screen?'#628c8e':'#839495';
    const weight=screen?Math.max(.7,m.width/850):.34;
    const dash=screen?'4 3':'2.5 1.2';
    const block=(points,ink,w,extra='')=>polyline(points,'stroke="'+ink+'" stroke-width="'+w+'" '+extra);
    let out=polygon([...B,...[...U].reverse()],'fill="'+fill+'"');
    if(screen)out+=polygon([B[selected],B[selected+1],U[selected+1],U[selected]],'fill="#b77c34"');
    if(m.flap.length)out+=polygon(m.flap,'fill="'+(screen?'#59684f':'#f2eee7')+'"');
    for(let i=0;i<n;i++){
      out+=line(U[i],B[i+1],'stroke="'+diag+'" stroke-width="'+weight*.7+'" stroke-dasharray="1.1 2.3"');
      if(i)out+=line(B[i],U[i],'stroke="'+fold+'" stroke-width="'+weight+'" stroke-dasharray="'+dash+'"');
    }
    out+=block(B,pen,weight*1.7,'id="bottom-rim"')+block(U,pen,weight*1.7,'id="upper-rim"');
    if(m.flap.length)out+=block(m.flap,pen,weight*1.7,'id="allowance"');
    for(const i of [0,n]){
      out+=line(B[i],U[i],'stroke="'+seam+'" stroke-width="'+weight*1.9+'" '+(i===0&&m.flap.length?'stroke-dasharray="'+dash+'"':''),'data-seam="'+i+'"');
      const inside=i===0?1:n-1;
      const point=midpoint(midpoint(B[i],U[i]),midpoint(B[inside],U[inside]),.24);
      const size=screen?12/screenScale:Math.min(3.5,Gore.dist(B[i],U[i])*.1);
      // Orient seam text along the generator. Keep endpoints identifiable on the paper.
      let angle=Math.atan2(U[i][1]-B[i][1],U[i][0]-B[i][0])*180/Math.PI;
      if(angle<-90)angle+=180;if(angle>90)angle-=180;
      out+='<g transform="rotate('+angle+' '+point[0]+' '+point[1]+')">'+label(point,i?'S2':'S1',size,seam)+'</g>';
    }
    const labelSize=screen?10/screenScale:Math.min(3,Gore.dist(B[0],B[1])*.38);
    for(let i=0;i<n;i++){
      if(screen && i!==selected && i%Math.max(1,Math.ceil(n/(screenScale*m.width<440?5:9))))continue;
      const pos=midpoint(midpoint(B[i],B[i+1]),midpoint(U[i],U[i+1]),.16);
      out+=label(pos,String(i+1).padStart(2,'0'),labelSize,screen?'#f4f3df':'#1a2627');
    }
    if(!screen){
      for(let i of [0,n]){
        for(const [ring,mark] of [[B,'B'],[U,'U']]){
          const p=ring[i];
          out+=label([p[0],p[1]-3],mark+i,3,pen);
        }
      }
      const y=m.y+m.height-27, x=m.x+8;
      out+=line([x,y],[x+50,y],'stroke="black" stroke-width=".4"','id="scale-50mm"');
      for(let i=0;i<=5;i++)out+=line([x+i*10,y],[x+i*10,y-2],'stroke="black" stroke-width=".3"');
      out+=label([x,y+5],'50 mm | 1:1',3,pen,'start');
      out+=label([x,y+10],m.id,3.5,pen,'start');
      specs(m.p).forEach((spec,i)=>{out+=label([x,y+16+i*5],spec,2.9,pen,'start');});
    }
    return out;
  }
  function svg(m){
    return '<svg xmlns="http://www.w3.org/2000/svg" width="'+m.width+'mm" height="'+m.height+'mm" viewBox="'+[m.x,m.y,m.width,m.height].join(' ')+'"><title>偏心放样尺 · 毫米裁样</title><metadata>'+JSON.stringify(m.p)+'</metadata>'+body(m)+'</svg>';
  }
  function profile(m,selected){
    const project=a=>[a[0]*.82-a[1]*.58,-a[2]*.92+(a[0]*.58+a[1]*.82)*.36];
    const [B,U]=m.rings.map(r=>r.map(project)),pts3=[...B,...U];
    const xs=pts3.map(v=>v[0]),ys=pts3.map(v=>v[1]);
    const w=Math.max(...xs)-Math.min(...xs),h=Math.max(...ys)-Math.min(...ys), weight=Math.max(w,h)/250;
    let art=block(B)+block(U);
    function block(p){return polyline(p,'stroke="#b3d2cd" stroke-width="'+weight*1.4+'"');}
    for(let i=0;i<m.p.n;i++)art+=line(B[i],U[i],'stroke="#71979a" stroke-width="'+weight*.7+'"');
    art+=polygon([B[selected],B[selected+1],U[selected+1],U[selected]],'fill="#d69e43" stroke="#ffcc69" stroke-width="'+weight+'"');
    return '<svg role="img" aria-label="两口平行的三维轴测线框，选中分片以金色表示" viewBox="'+[Math.min(...xs)-w*.08,Math.min(...ys)-h*.08,w*1.16,h*1.16].join(' ')+'">'+art+'</svg>';
  }
  function pages(m){
    const cw=190,ch=250, overlap=10, sx=cw-overlap,sy=ch-overlap;
    const cols=Math.max(1,Math.ceil((m.width-overlap)/sx)),rows=Math.max(1,Math.ceil((m.height-overlap)/sy));
    const art=body(m); let out='';
    for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){
      const x=m.x+c*sx, y=m.y+r*sy;
      let marks='';
      for(const a of [5,cw-5])for(const b of [5,ch-5]){
        marks+='<path d="M'+(a-3)+' '+b+'h6 M'+a+' '+(b-3)+'v6" stroke="#525252" stroke-width=".22"/>';
      }
      out+='<section class="sheet"><h2>偏心放样尺 · '+m.id+' · '+(r+1)+' 行 '+(c+1)+' 列 / 共 '+rows+' 行 '+cols+' 列</h2><svg width="190mm" height="250mm" viewBox="0 0 190 250"><svg width="190" height="250" viewBox="'+[x,y,cw,ch].join(' ')+'">'+art+'</svg>'+marks+'</svg><footer>'+specs(m.p).join(' · ')+'<br/>实尺 100% · 相邻纸张重叠 10 mm，对准两处十字。实线裁切；虚线折叠；点线验算。<br/>B 为大口，U 为小口；S1 对 S2，同名管口端点相合。校尺 <svg width="50mm" height="3mm" viewBox="0 0 50 3"><path d="M.12 0V2H49.88V0" fill="none" stroke="black" stroke-width=".24"/></svg> 50 mm</footer></section>';
    }
    return {cols,rows,html:out};
  }
  return {body,svg,profile,pages};
})();
