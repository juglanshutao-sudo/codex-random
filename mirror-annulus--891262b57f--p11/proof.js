'use strict';
// Index the paths of the generated SVG itself. Coordinates use the rounded
// millimeter values received by the printer, independent of the editable pixels.
const PrintView = (() => {
  const palette=Plate.colors.map(h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)));
  const bin=8;
  function fromSvg(svg) {
    const buckets=new Map();
    for(const path of svg.querySelectorAll('#paper-ink path')){
      const color=Plate.colors.indexOf(path.getAttribute('fill'));
      for(const token of path.getAttribute('d').matchAll(/M([^Z]+)Z/g)){
        const points=token[1].split('L').map(s=>s.split(' ').map(Number));
        const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
        const x0=Math.floor(Math.min(...xs)/bin),x1=Math.floor(Math.max(...xs)/bin);
        const y0=Math.floor(Math.min(...ys)/bin),y1=Math.floor(Math.max(...ys)/bin);
        const poly={color,points};
        for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
          const id=x+','+y;
          if(!buckets.has(id)) buckets.set(id,[]);
          buckets.get(id).push(poly);
        }
      }
    }
    return buckets;
  }
  function at(buckets,x,y){
    const bucket=buckets.get(Math.floor(x/bin)+','+Math.floor(y/bin));
    if(!bucket) return 0;
    for(const {points,color} of bucket){
      let inside=false;
      for(let a=0,b=3;a<4;b=a++){
        const [ax,ay]=points[a],[bx,by]=points[b];
        if((ay>y)!==(by>y)&&x<ax+(y-ay)*(bx-ax)/(by-ay)) inside=!inside;
      }
      if(inside) return color;
    }
    return 0;
  }
  function render(canvas,buckets,doc,shift){
    const factor=3,w=Optics.width*factor,h=Optics.rows*factor;
    const frame=document.createElement('canvas');frame.width=w;frame.height=h;
    const ctx=frame.getContext('2d'),image=ctx.createImageData(w,h);
    let changed=0,visible=0,ink=0;
    for(let j=0;j<h;j++) for(let i=0;i<w;i++){
      const ray=Optics.trace(...Optics.plane((i+.5)/factor,(j+.5)/factor,doc.geometry),doc.geometry,shift);
      let color=0;
      if(ray.status==='ok') color=at(buckets,Optics.cx+ray.p[0],Optics.cy-ray.p[1]);
      const k=(j*w+i)*4, rgb=palette[color];
      image.data[k]=rgb[0];image.data[k+1]=rgb[1];image.data[k+2]=rgb[2];image.data[k+3]=255;
      if(i%factor===1 && j%factor===1){
        if(ray.status==='ok') visible++;
        if(color) ink++;
        if(color!==doc.pixels[Math.floor(j/factor)*60+Math.floor(i/factor)]) changed++;
      }
    }
    ctx.putImageData(image,0,0);
    const target=canvas.getContext('2d');target.imageSmoothingEnabled=false;
    target.drawImage(frame,0,0,canvas.width,canvas.height);
    return {changed,visible,ink};
  }
  return {fromSvg,render};
})();
