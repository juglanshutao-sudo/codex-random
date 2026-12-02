"use strict";
class PlateRenderer {
  constructor(canvas){
    this.canvas=canvas;
    this.ctx=canvas.getContext('2d',{alpha:false});
    this.surface=document.createElement('canvas');
    this.surface.width=canvas.width;this.surface.height=canvas.height;
    this.palette=[[166,211,189],[255,211,129],[213,168,112]];
    this.cacheValid=false;
    this.makeTexture();
  }
  makeTexture(){
    const texture=this.texture=document.createElement('canvas');
    texture.width=200;texture.height=190;
    const ctx=texture.getContext('2d'),data=ctx.createImageData(texture.width,texture.height);
    let n=123891;
    for(let i=0;i<data.data.length;i+=4){
      n=(Math.imul(n,1664525)+1013904223)>>>0;
      const v=n%2?210:8;
      data.data[i]=v;data.data[i+1]=v;data.data[i+2]=v;data.data[i+3]=(n>>>12)%17;
    }
    ctx.putImageData(data,0,0);
  }
  background(scene) {
    const c=this.surface.getContext('2d'),s=this.surface.width/Optics.WIDTH;
    c.setTransform(s,0,0,s,0,0);
    const g=c.createRadialGradient(480,270,30,500,285,680);
    g.addColorStop(0,'#273b32');g.addColorStop(.69,'#1b3029');g.addColorStop(1,'#10231e');
    c.fillStyle=g;c.fillRect(0,0,1000,590);
    c.fillStyle=c.createPattern(this.texture,'repeat');c.fillRect(0,0,1000,590);
    c.strokeStyle='rgba(206,214,183,.22)';c.lineWidth=.7;
    c.beginPath();
    for(const [x,y,dx,dy] of [[16,16,1,1],[984,16,-1,1],[16,574,1,-1],[984,574,-1,-1]]){
      c.moveTo(x,y+dy*13);c.lineTo(x,y);c.lineTo(x+dx*13,y);
    }
    c.stroke();
    if(scene.view!=='light')scene.layers.forEach((layer,i)=>{
      const clr=this.palette[i],alone=scene.view==='grooves';
      const arc=new Path2D(),accent=new Path2D();
      const lo=Optics.radians(-90-Optics.LIMIT),hi=Optics.radians(-90+Optics.LIMIT);
      for(let j=0;j<layer.points.length;j++){
        const [x,y]=layer.points[j],r=layer.radius;
        for(const path of j%27===0?[arc,accent]:[arc]){
          path.moveTo(x+r*Math.cos(lo),y+r+r*Math.sin(lo));
          path.arc(x,y+r,r,lo,hi);
        }
      }
      c.lineWidth=alone?.66:.55;
      c.strokeStyle='rgba('+clr+','+(alone?.30:.105)+')';c.stroke(arc);
      c.lineWidth=alone?.9:.66;
      c.strokeStyle='rgba('+clr+','+(alone?.48:.22)+')';c.stroke(accent);
    });
    this.cacheValid=true;
  }
  draw(scene, cursor=null){
    if(!this.cacheValid)this.background(scene);
    const c=this.ctx,s=this.canvas.width/Optics.WIDTH;
    c.setTransform(1,0,0,1,0,0);c.drawImage(this.surface,0,0);
    c.setTransform(s,0,0,s,0,0);
    if(scene.view!=='grooves'){
      const a=Optics.radians(scene.angle),sn=Math.sin(a),cs=Math.cos(a);
      scene.layers.forEach(({points,radius},i)=>{
        const buckets=Array.from({length:5},()=>new Path2D()),tails=new Path2D();
        const dx=radius*sn,dy=radius*(1-cs),clr=this.palette[i];
        for(const [x,y,p] of points){
          const X=x+dx,Y=y+dy;
          const bucket=Math.min(4,Math.floor(p*3.1)),sz=.55+p*.42;
          buckets[bucket].moveTo(X+sz,Y);buckets[bucket].arc(X,Y,sz,0,2*Math.PI);
          if(p>.57){
            const half=p*2.4;
            tails.moveTo(X-half*cs,Y-half*sn);tails.lineTo(X+half*cs,Y+half*sn);
          }
        }
        c.strokeStyle='rgba('+clr+',.43)';c.lineCap='round';c.lineWidth=.95;c.stroke(tails);
        buckets.forEach((path,k)=>{
          c.fillStyle='rgba('+clr+','+[.34,.62,.86,.98,1][k]+')';c.fill(path);
        });
      });
    }
    if(cursor){
      const [x,y]=cursor;c.lineWidth=1.2;c.strokeStyle='#fff0bf';c.beginPath();
      c.arc(x,y,9,0,2*Math.PI);c.moveTo(x-15,y);c.lineTo(x-5,y);c.moveTo(x+5,y);c.lineTo(x+15,y);
      c.moveTo(x,y-15);c.lineTo(x,y-5);c.moveTo(x,y+5);c.lineTo(x,y+15);c.stroke();
    }
  }
}
