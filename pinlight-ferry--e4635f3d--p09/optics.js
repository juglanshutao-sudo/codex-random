/* Each raised pin projects a capsule onto paper. Occlusion is a sample-set union. */
(function(root) {
  const W=128, H=80, SCALE=4, RADIUS=.35, STEP=.38;
  function projection(height, azimuth, elevation) {
    const angle=azimuth*Math.PI/180;
    const length=height*STEP/Math.tan(elevation*Math.PI/180);
    return [-Math.cos(angle)*length, Math.sin(angle)*length];
  }
  function kernel(level, az, el, scale) {
    const [dx,dy]=projection(level,az,el).map(n=>n*scale);
    const radius=RADIUS*scale, points=[];
    for(let y=Math.floor(Math.min(0,dy)-radius); y<=Math.ceil(Math.max(0,dy)+radius); y++)
      for(let x=Math.floor(Math.min(0,dx)-radius); x<=Math.ceil(Math.max(0,dx)+radius); x++) {
        const px=x+.5, py=y+.5;
        const t=Math.max(0,Math.min(1,(px*dx+py*dy)/(dx*dx+dy*dy||1)));
        if((px-t*dx)**2+(py-t*dy)**2<=radius*radius) points.push([x,y]);
      }
    return points;
  }
  function coverage(heights, az, el, w=W, h=H, scale=SCALE) {
    const rw=w*scale,rh=h*scale, mask=new Uint8Array(rw*rh), kernels=[];
    for(let i=0;i<heights.length;i++) {
      const height=heights[i];
      if(!height)continue;
      const cx=(i%w+.5)*scale,cy=(Math.floor(i/w)+.5)*scale;
      const points=kernels[height] ||= kernel(height,az,el,scale);
      for(const [x,y] of points) {
        const xx=cx+x,yy=cy+y;
        if(xx>=0&&xx<rw&&yy>=0&&yy<rh) mask[yy*rw+xx]=1;
      }
    }
    return mask;
  }
  function grain(i) {
    let n=Math.imul(i+111,0x45d9f3b);
    n=Math.imul(n^(n>>>16),0x45d9f3b);
    return ((n^(n>>>16))>>>0)/4294967296;
  }
  function paint(canvas,bed,light) {
    const rw=W*SCALE,rh=H*SCALE,mask=coverage(bed,light.az,light.el);
    if(canvas.width!==rw||canvas.height!==rh){canvas.width=rw;canvas.height=rh;}
    const ctx=canvas.getContext('2d'),out=ctx.createImageData(rw,rh);
    // Aperture integrates the binary shadow over a 7x7 receptive field. Keep a sharp core
    // so isolated pins remain visible while distant, shallow forms resolve into half-tones.
    const stride=rw+1, area=new Uint32Array(stride*(rh+1));
    for(let y=0;y<rh;y++) {
      let row=0;
      for(let x=0;x<rw;x++){row+=mask[y*rw+x];area[(y+1)*stride+x+1]=area[y*stride+x+1]+row;}
    }
    for(let i=0,j=0;i<mask.length;i++,j+=4) {
      const x=i%rw,y=Math.floor(i/rw), pin=(x>>2)+(y>>2)*W;
      const x0=Math.max(0,x-3),x1=Math.min(rw,x+4),y0=Math.max(0,y-3),y1=Math.min(rh,y+4);
      const soft=(area[y1*stride+x1]-area[y1*stride+x0]-area[y0*stride+x1]+area[y0*stride+x0])/((x1-x0)*(y1-y0));
      const shade=.22*mask[i]+.78*soft, n=grain(i)*8, edge=Math.abs(x/rw-.51)*4+Math.abs(y/rh-.48)*4;
      const dot=(x%4===2 && y%4===2) ? (bed[pin]>0?21:-18) : 0;
      const base=232-202*shade+n-edge+dot*.6;
      out.data[j]=base+5*(1-shade); out.data[j+1]=base+3;
      out.data[j+2]=base-5+8*shade; out.data[j+3]=255;
    }
    ctx.putImageData(out,0,0);
  }
  const api={W,H,SCALE,STEP,RADIUS,projection,kernel,coverage,grain,paint};
  if(typeof module!=='undefined')module.exports=api;
  root.Optics=api;
})(globalThis);
