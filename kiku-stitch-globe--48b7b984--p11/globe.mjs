import {TAU,camera,visible,point,clamp} from './model.mjs';
const meridians=Array.from({length:8},(_,line)=>Array.from({length:81},(_,i)=>point(line,i/40)));
const equator=Array.from({length:161},(_,i)=>point(i/20,1));
export class Globe {
  constructor(canvas) {
    this.canvas=canvas;
    this.yaw=-0.69;this.tilt=0.32;
    this.basis=null;this.handles=[];
    this.surface=document.createElement('canvas');
  }
  skin(size) {
    const stamp=[size,this.yaw,this.tilt].join('/');
    if(stamp===this.basis)return this.surface;
    this.basis=stamp;
    const s=this.surface;s.width=size;s.height=size;
    const ctx=s.getContext('2d'), frame=ctx.createImageData(size,size);
    const sy=Math.sin(this.yaw),cy=Math.cos(this.yaw),st=Math.sin(this.tilt),ct=Math.cos(this.tilt);
    for(let y=0;y<size;y++)for(let x=0;x<size;x++){
      const u=(x+0.5)*2/size-1,v=(y+0.5)*2/size-1,sq=1-u*u-v*v;
      if(sq<=0)continue;
      const z=Math.sqrt(sq),a=-sy*u+ct*cy*v+st*cy*z,b=cy*u+ct*sy*v+st*sy*z,c=-st*v+ct*z;
      const slant=a*.67+b*.53+c*.52;
      const thread=Math.sin(slant*618+3*Math.sin(9*b+c))*.55+Math.sin((b*.77-a*.25+c*.56)*543)*.23+Math.sin((a*.19+b*.2-c*.8)*737)*.22;
      const light=Math.max(0,-.44*u-.53*v+.71*z),noise=Math.sin((x*31+y*53)%341)*1.5;
      const shade=light*36+z*7+thread*(5+light*6)+noise;
      const k=4*(y*size+x);frame.data[k]=15+shade*.79;frame.data[k+1]=30+shade;frame.data[k+2]=30+shade*.86;frame.data[k+3]=Math.min(255,sq*size*100);
    }
    ctx.putImageData(frame,0,0);return s;
  }
  draw(d,segments,step,options) {
    const canvas=this.canvas,w=canvas.clientWidth,h=canvas.clientHeight,scale=Math.min(window.devicePixelRatio||1,2);
    if(!w||!h)return;
    if(canvas.width!==Math.round(w*scale)||canvas.height!==Math.round(h*scale)){
      canvas.width=Math.round(w*scale);canvas.height=Math.round(h*scale);
    }
    const ctx=canvas.getContext('2d');ctx.setTransform(scale,0,0,scale,0,0);ctx.clearRect(0,0,w,h);
    const r=Math.min(w*.41,h*.435),cx=w/2,cy=h*.475;
    this.layout={r,cx,cy,w,h};const proj=camera(this.yaw,this.tilt);this.project=proj;
    ctx.save();ctx.translate(cx,cy+r*1.04);ctx.scale(1,.09);
    const shadow=ctx.createRadialGradient(0,0,1,0,0,r*.91);
    shadow.addColorStop(0,'rgba(31,51,47,.37)');shadow.addColorStop(.55,'rgba(31,51,47,.14)');shadow.addColorStop(1,'rgba(31,51,47,0)');
    ctx.fillStyle=shadow;ctx.fillRect(-r,-r,r*2,r*2);ctx.restore();
    ctx.drawImage(this.skin(Math.round(clamp(r*2*scale,140,760))),cx-r,cy-r,2*r,2*r);
    ctx.lineCap='round';ctx.lineJoin='round';
    const path=(samples)=>{
      const p=new Path2D();
      for(const run of visible(samples,proj)){
        run.forEach((v,i)=>p[i?'lineTo':'moveTo'](cx+v[0]*r,cy+v[1]*r));
      }
      return p;
    };
    if(options.grid){
      ctx.strokeStyle='#bba573';ctx.lineWidth=1.0;
      for(const m of [...meridians,equator])ctx.stroke(path(m));
    }
    const diameter=Math.max(.45,r*TAU*d.thread/d.circumference);
    for(let i=0;i<step;i++){
      const seg=segments[i],p=path(seg.points);
      ctx.strokeStyle='rgba(27,25,23,.75)';ctx.lineWidth=diameter*1.22;ctx.stroke(p);
      ctx.strokeStyle=seg.color;ctx.lineWidth=diameter;ctx.stroke(p);
      ctx.setLineDash([.7,2.1]);ctx.strokeStyle='rgba(255,249,212,.38)';ctx.lineWidth=diameter*.43;ctx.stroke(p);ctx.setLineDash([]);
    }
    if(step>0&&step<segments.length){
      const end=proj(segments[step-1].b.p);
      if(end[2]>=0){ctx.beginPath();ctx.arc(cx+r*end[0],cy+r*end[1],5,0,TAU);ctx.fillStyle='#fff9e4';ctx.fill();ctx.lineWidth=2;ctx.strokeStyle='#9e3929';ctx.stroke();}
    }
    this.handles=[];
    if(options.edit){
      const g=options.group,base=d.start-1+(g==='B'?1:0);
      for(const [name,label,line] of [['near','内',base],['far','外',(base+1)%8]]){
        const v=proj(point(line,d.anchors[g][name]));
        if(v[2]<0)continue;
        const x=cx+r*v[0],y=cy+r*v[1];
        this.handles.push({x,y,name,line});
        ctx.beginPath();ctx.arc(x,y,12,0,TAU);ctx.fillStyle='#fdf8ea';ctx.fill();ctx.lineWidth=2;ctx.strokeStyle='#9a3b2a';ctx.stroke();
        ctx.fillStyle='#532e21';ctx.font='bold 13px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(label,x,y);
      }
    }
  }
  closest(handle,x,y){
    const bounds=handle.name==='near'?[.03,.35]:[.42,.90],{cx,cy,r}=this.layout;
    let best=null,distance=Infinity;
    for(let i=Math.round(bounds[0]*1000);i<=Math.round(bounds[1]*1000);i++){
      const f=i/1000,p=this.project(point(handle.line,f));if(p[2]<0)continue;
      const dist=Math.hypot(x-cx-r*p[0],y-cy-r*p[1]);if(dist<distance){distance=dist;best=f;}
    }
    return best;
  }
}
