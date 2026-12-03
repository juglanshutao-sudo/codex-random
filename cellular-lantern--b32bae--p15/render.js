/* Orthographic tissue leaves. A depth buffer preserves the order of crossing folds. */
function renderAssembly(canvas,d,orbit) {
  const bounds=canvas.getBoundingClientRect(), w=Math.round(bounds.width), h=Math.round(bounds.height);
  if(!w||!h)return;
  const ratio=Math.min(devicePixelRatio||1,1.75), W=Math.round(w*ratio),H=Math.round(h*ratio);
  if(canvas.width!==W||canvas.height!==H){canvas.width=W;canvas.height=H}
  const ctx=canvas.getContext('2d');ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,w,h);
  const R=Math.max(...d.profile.map(p=>p[1])),scale=Math.min((w-84)/(2*R),(h-56)/(d.height+.18*R));
  const cx=w*.50,cy=h*.50+6, tilt=.17;
  const project=(x,y,z)=>[(cx+x*scale)*ratio,(cy+(y*Math.cos(tilt)+z*Math.sin(tilt))*scale)*ratio,z*Math.cos(tilt)-y*Math.sin(tilt)];
  const top=project(0,-d.height/2,0)[1]/ratio,bottom=project(0,d.height/2,0)[1]/ratio;
  const grounding=ctx.createRadialGradient(cx,0,0,cx,0,R*scale*.66);
  grounding.addColorStop(0,'#45322532');grounding.addColorStop(1,'#45322500');
  ctx.save();ctx.translate(0,bottom+10);ctx.scale(1,.09);ctx.fillStyle=grounding;ctx.fillRect(cx-R*scale,-R*scale,2*R*scale,2*R*scale);ctx.restore();
  ctx.strokeStyle='#8f7764';ctx.lineWidth=.8;ctx.beginPath();ctx.moveTo(cx,-2);ctx.lineTo(cx,top+2);ctx.stroke();
  const ticksX=cx+R*scale+14;
  if(ticksX<w-24&&w>360){
    ctx.strokeStyle='#897d6b88';ctx.beginPath();ctx.moveTo(ticksX,top);ctx.lineTo(ticksX,bottom);
    for(const y of [top,bottom]){ctx.moveTo(ticksX-4,y);ctx.lineTo(ticksX+4,y)}ctx.stroke();
    ctx.save();ctx.translate(ticksX+10,cy);ctx.rotate(-Math.PI/2);ctx.textAlign='center';ctx.fillStyle='#736a5c';ctx.font='10px monospace';ctx.fillText(d.height+' mm',0,0);ctx.restore();
  }
  const raster=ctx.createImageData(W,H), pixels=raster.data, depth=new Float32Array(W*H);depth.fill(-Infinity);
  const colors=Plica.palettes[d.palette].map(c=>[1,3,5].map(j=>parseInt(c.slice(j,j+2),16)));
  function triangle(a,b,c,rgb,brightness){
    const den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);if(Math.abs(den)<1e-5)return;
    const x0=Math.max(0,Math.floor(Math.min(a[0],b[0],c[0]))),x1=Math.min(W-1,Math.ceil(Math.max(a[0],b[0],c[0])));
    const y0=Math.max(0,Math.floor(Math.min(a[1],b[1],c[1]))),y1=Math.min(H-1,Math.ceil(Math.max(a[1],b[1],c[1])));
    const du=(b[1]-c[1])/den,dv=(c[1]-a[1])/den;
    for(let y=y0;y<=y1;y++){
      let u=((b[1]-c[1])*(x0+.5-c[0])+(c[0]-b[0])*(y+.5-c[1]))/den;
      let v=((c[1]-a[1])*(x0+.5-c[0])+(a[0]-c[0])*(y+.5-c[1]))/den;
      for(let x=x0;x<=x1;x++,u+=du,v+=dv){
        if(u<-.000001||v<-.000001||u+v>1.000001)continue;
        const z=u*a[2]+v*b[2]+(1-u-v)*c[2],k=y*W+x;if(z<=depth[k])continue; depth[k]=z;
        const lum=brightness*(.79+.27*Math.max(0,Math.min(1,z/R)))+(((x*31+y*17)%11)-5)*.002;
        for(let j=0;j<3;j++)pixels[k*4+j]=Math.max(0,Math.min(255,rgb[j]*lum+Math.max(0,lum-1)*36));
        pixels[k*4+3]=255;
      }
    }
  }
  const gap=d.angle*Math.PI/180/d.layers, levels=new Set(d.profile.map(p=>p[0]*d.height));
  for(let y=d.pitch/4;y<d.height;y+=d.pitch/4)levels.add(y);
  const ys=[...levels].sort((a,b)=>a-b);
  function vertex(j,y,u){
    const wave=Math.cos(Math.PI*(y-d.pitch/2)/d.pitch);
    const theta=orbit+gap*(j+(j%2?-1:1)*.5*wave);
    const r=u*Plica.radius(d,y);
    return [r*Math.cos(theta),y-d.height/2,r*Math.sin(theta)];
  }
  for(let j=0;j<d.layers;j++){
    const color=colors[j%2];
    for(let n=1;n<ys.length;n++){
      const y=ys[n-1], next=ys[n];
      // Small radial panels approximate the twisted leaf without triangles spanning its full width.
      for(let band=0;band<5;band++){
        const u=band/5, outer=(band+1)/5;
        const v0=vertex(j,y,u),v1=vertex(j,y,outer),v2=vertex(j,next,outer),v3=vertex(j,next,u);
        const mid=(y+next)/2, inside=vertex(j,mid,u), outside=vertex(j,mid,outer);
        const ex=outside[0]-inside[0],ez=outside[2]-inside[2];
        const lo=vertex(j,y,(u+outer)/2),hi=vertex(j,next,(u+outer)/2);
        const dx=hi[0]-lo[0],dy=hi[1]-lo[1],dz=hi[2]-lo[2];
        const nx=-ez*dy,ny=ez*dx-ex*dz,nz=ex*dy;
        const len=Math.hypot(nx,ny,nz)||1,sgn=nz*Math.cos(tilt)-ny*Math.sin(tilt)>=0?1:-1;
        const light=sgn*(-.53*nx-.55*ny+.64*nz)/len;
        const tone=(.81+.40*light)*(.60+.48*outer);
        const q=[v0,v1,v2,v3].map(v=>project(...v));
        triangle(q[0],q[1],q[2],color,tone);
        triangle(q[0],q[2],q[3],color,tone);
      }
    }
  }
  const off=renderAssembly.surface||(renderAssembly.surface=document.createElement('canvas'));
  off.width=W;off.height=H;off.getContext('2d').putImageData(raster,0,0);ctx.drawImage(off,0,0,w,h);
}
