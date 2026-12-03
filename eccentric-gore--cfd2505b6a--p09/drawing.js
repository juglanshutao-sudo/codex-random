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
    const q=Object.fromEntries(Object.entries(p).map(([k,v])=>[k,Number(v.toFixed(3))]));
    return ['D='+q.D+' d='+q.d+' H='+q.h+' N='+q.n,
      'X='+q.dx+' Y='+q.dy+' A='+q.angle+'° T='+q.tab+' mm'];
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
  const pageBox={width:190,height:250,dx:180,dy:240};
  function plan(m){
    function orientation(width,height,turn){
      const cols=Math.max(1,Math.ceil((width-10)/pageBox.dx));
      const rows=Math.max(1,Math.ceil((height-10)/pageBox.dy));
      return {width,height,turn,cols,rows,count:cols*rows};
    }
    const straight=orientation(m.width,m.height,0), rotated=orientation(m.height,m.width,90);
    const selected=rotated.count<straight.count?rotated:straight;
    return {...selected,straightCount:straight.count};
  }
  function registration(r,c){
    let marks='';
    for(let j=0;j<2;j++)for(let i=0;i<2;i++){
      const a=5+i*pageBox.dx,b=5+j*pageBox.dy;
      const name='P'+(r+j+1)+'-'+(c+i+1);
      marks+='<path d="M'+(a-3)+' '+b+'h6 M'+a+' '+(b-3)+'v6" stroke="#525252" stroke-width=".22"/>';
      marks+=label([a+(i?-4:4),b+(j?-2:2)],name,2.7,'#394247',i?'end':'start');
    }
    return marks;
  }
  function pages(m){
    const {cols,rows,turn}=plan(m), {width:cw,height:ch,dx,dy}=pageBox;
    const shift=turn?'matrix(0 1 -1 0 '+(m.y+m.height)+' '+(-m.x)+')':'translate('+(-m.x)+' '+(-m.y)+')';
    const art='<g transform="'+shift+'">'+body(m)+'</g>';
    const ruler='<svg width="57mm" height="17mm" viewBox="0 0 57 17" aria-label="X 50 mm、Y 10 mm 校准尺"><path d="M2 2V12H52 M2 2H4 M52 10V12" fill="none" stroke="#131d26" stroke-width=".32"/>'+label([26,15],'X 50 mm',2.7,'#131d26')+label([6,4],'Y 10 mm',2.7,'#131d26','start')+'</svg>';
    let out='';
    for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){
      const viewport=[c*dx,r*dy,cw,ch].join(' ');
      out+='<section class="sheet"><h2>'+m.id+' · '+(r+1)+' 行 '+(c+1)+' 列 / 共 '+rows+' 行 '+cols+' 列 · A4.3 / '+turn+'°</h2>'
        +'<svg width="190mm" height="250mm" viewBox="0 0 190 250"><svg width="190" height="250" overflow="hidden" viewBox="'+viewport+'">'+art+'</svg>'+registration(r,c)+'</svg>'
        +'<footer><div><b>'+specs(m.p).join(' · ')+'</b><br/>实尺 100% · 重叠 10 mm，按同名 P 号对准两个十字。<br/>实线裁，虚线折；S1 对 S2，B 对 B，U 对 U。</div>'+ruler+'</footer></section>';
    }
    return {cols,rows,html:out};
  }
  return {body,svg,profile,plan,pages};
})();
