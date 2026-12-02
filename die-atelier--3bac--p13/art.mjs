const TAU=2*Math.PI;
function pen(c,pts,close=false,fill=null,stroke=null,width=1) {
  c.beginPath(); pts.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y)); if(close)c.closePath();
  if(fill){c.fillStyle=fill;c.fill();} if(stroke){c.strokeStyle=stroke;c.lineWidth=width;c.stroke();}
}
function ellipse(c,x,y,rx,ry,fill,stroke,width=1) {
  c.beginPath();c.ellipse(x,y,rx,ry,0,0,TAU);
  if(fill){c.fillStyle=fill;c.fill();} if(stroke){c.lineWidth=width;c.strokeStyle=stroke;c.stroke();}
}
function setup(el,w,h) {
  const d=Math.min(devicePixelRatio||1,2);
  el.width=Math.round(w*d);el.height=Math.round(h*d);
  const c=el.getContext('2d');c.scale(d,d); return c;
}
function emblem(c,kind) {
  const brass='#874329',glass='#225e69';
  if (kind==='p'){
    pen(c,[[0,-.32],[.31,0],[0,.32],[-.31,0]],true,'#7f5982');
    pen(c,[[0,-.23],[.10,.02],[0,.23],[-.1,-.02]],true,'#e2c4cb');
    return;
  }
  const b=kind[0]==='b', color=b?brass:glass;
  const single=()=>{
    if(b) {
      const pts=Array.from({length:24},(_,i)=>{const r=i%4===0?.32:i%2===0?.28:.23;const a=i*TAU/24-Math.PI/2;return [r*Math.cos(a),r*Math.sin(a)];});
      pen(c,pts,true,color);ellipse(c,0,0,.13,.13,'#f2cf8b',null);
      ellipse(c,0,0,.065,.065,color,null);
    } else {
      pen(c,[[-.30,-.09],[-.15,-.25],[.15,-.25],[.30,-.09],[0,.30]],true,color);
      pen(c,[[-.23,-.07],[.23,-.07],[0,.20],[-.08,-.07],[0,-.18],[.08,-.07],[0,.20]],false,null,'#add6ce',.025);
    }
  };
  if(kind.length===2){for(const x of [-.19,.19]){c.save();c.translate(x,0);c.scale(.64,.64);single();c.restore();}}else single();
}
function face(c,corners,kind,tint) {
  const [o,u,,v]=corners;
  c.save();c.transform(u[0]-o[0],u[1]-o[1],v[0]-o[0],v[1]-o[1],o[0],o[1]);
  c.beginPath();c.roundRect(.018,.018,.964,.964,.09);c.fillStyle=tint;c.fill();c.strokeStyle='#a59169';c.lineWidth=.018;c.stroke();
  c.beginPath();c.roundRect(.07,.07,.86,.86,.055);c.lineWidth=.012;c.strokeStyle='rgba(99,74,43,.55)';c.stroke();
  c.translate(.5,.5);emblem(c,kind);c.restore();
}
function die(c,x,y,size,top,left,right,rotation) {
  c.save();c.translate(x,y);c.rotate(rotation);c.scale(size,size);
  const a=[0,-.76],b=[.76,-.38],d=[-.76,-.38],e=[0,.02],f=[.76,.47],g=[0,.90],h=[-.76,.47];
  pen(c,[a,b,f,g,h,d],true,'#8d754d','#223736',.035);
  face(c,[d,e,g,h],left,'#d4bb8e');face(c,[e,b,f,g],right,'#b79b70');
  face(c,[a,b,e,d],top,'#f3e1bb');c.restore();
}
// Indexed by upper socket. Each entry is [visible left, visible right].
// Opposite socket numbers sum to seven. F1 above F2/F3 fixes the die's handedness.
export const visibleSides=[[1,2],[5,2],[1,5],[0,4],[5,3],[3,4]];
export function tray(el,faces,slots,rolled) {
  const box=el.getBoundingClientRect(),w=box.width,h=box.height,c=setup(el,w,h);
  const s=Math.min(w/570,h/220);
  const grid=23*s;
  c.strokeStyle='rgba(159,198,174,.075)';c.lineWidth=1;
  for(let x=0;x<w;x+=grid){c.beginPath();c.moveTo(x,0);c.lineTo(x,h);c.stroke();}
  for(let y=0;y<h;y+=grid){c.beginPath();c.moveTo(0,y);c.lineTo(w,y);c.stroke();}
  c.save();c.translate(w*.5,h*.48);c.scale(s,s);
  c.lineWidth=1;
  for(const center of [-101,101]) {
    c.setLineDash([2,6]);ellipse(c,center,4,80,64,null,'#5a7770');c.setLineDash([]);
    for(const v of [-1,1]){pen(c,[[center+82*v,3],[center+91*v,3]],false,null,'#79988b');}
    const sh=c.createRadialGradient(center,54,3,center,54,83);sh.addColorStop(0,'#102424');sh.addColorStop(1,'rgba(12,30,30,0)');ellipse(c,center,49,80,22,sh,null);
  }
  for(let i=0;i<2;i++){
    const k=slots[i], [l,r]=visibleSides[k];
    die(c,i?102:-104,i?-3:-4,i?59:65,faces[k],faces[l],faces[r],i?.14:-.12);
    c.textAlign='center';c.fillStyle='#bad3c1';c.font='11px monospace';
    c.fillText(rolled?'CAST '+(i?'B':'A')+'  /  F'+(k+1):i?'REVERSE VIEW':'OBVERSE VIEW',i?102:-104,95);
  }
  c.restore();
  for(const [x,y,dx,dy] of [[12,12,1,1],[w-12,12,-1,1],[12,h-12,1,-1],[w-12,h-12,-1,-1]]){
    pen(c,[[x+dx*9,y],[x,y],[x,y+dy*9]],false,null,'#6e8b7b');
  }
}
// Drafting-plate illustrations use a common set of original compass-and-ruler primitives.
export function instrument(el,art) {
  const w=210,h=112,c=setup(el,w,h),ink='#574d39',faint='#b8ad96',paper='#e9dfc7';
  const line=(p,col=ink,t=1.4)=>pen(c,p,false,null,col,t);
  const poly=(p,fill=paper)=>pen(c,p,true,fill,ink,1.45);
  const oval=(x,y,rx,ry,t=1.25)=>ellipse(c,x,y,rx,ry,null,ink,t);
  const ticks=(x,y,r,step=12)=>{
    for(let i=0;i<step;i++){const a=i*TAU/step;line([[x+(r-3)*Math.cos(a),y+(r-3)*Math.sin(a)],[x+r*Math.cos(a),y+r*Math.sin(a)]],ink,.85);}
  };
  line([[10,56],[200,56]],faint,.7);line([[105,3],[105,107]],faint,.7);
  for(const x of [15,65,145,195]){line([[x,53],[x,59]],faint,.8);}
  c.save(); c.translate(105,54);
  if(art==='lantern'||art==='hourglass') {
    const lamp=art==='lantern';
    poly([[-22,-31],[22,-31],[25,-27],[-25,-27]]);
    poly([[-25,33],[25,33],[20,38],[-20,38]]);
    for(const x of [-23,23])line([[x,-26],[x,32]],ink,2);
    if(lamp){
      poly([[-27,-32],[0,-43],[27,-32]]);oval(0,-44,5,6);
      poly([[-15,-23],[15,-23],[17,25],[-17,25]]);oval(0,17,5,8);
      for(let y=-18;y<25;y+=5)line([[-14,y],[-7,y-5]],faint,1);
      line([[0,24],[0,30]]);
    }else{
      line([[-16,-26],[-13,-13],[-2,0],[-2,5],[-14,21],[-16,31]]);line([[16,-26],[13,-13],[2,0],[2,5],[14,21],[16,31]]);
      poly([[-10,-16],[10,-16],[0,-3]],'#bfa675');poly([[-13,28],[0,16],[13,28]],'#bfa675');
    }
  }else if(art==='sextant'){
    const pts=[[0,-35]];for(let i=0;i<=20;i++){const a=(44+i*4.6)*Math.PI/180;pts.push([58*Math.cos(a),-35+58*Math.sin(a)]);}poly(pts);
    const inner=[[0,-28]];for(let i=0;i<=20;i++){const a=(48+i*4.2)*Math.PI/180;inner.push([45*Math.cos(a),-35+45*Math.sin(a)]);}poly(inner);
    line([[9,-42],[-19,33]],ink,4);oval(0,-34,4,4);
    for(let i=0;i<=12;i++){const a=(46+i*7.5)*Math.PI/180;line([[53*Math.cos(a),-35+53*Math.sin(a)],[57*Math.cos(a),-35+57*Math.sin(a)]],ink,1);}
    poly([[8,-10],[34,-28],[37,-23],[11,-6]]);
  }else if(art==='lens'){
    c.rotate(-.25);poly([[13,-5],[49,-5],[49,6],[13,6]]);
    oval(-11,0,29,32,2);oval(-11,0,24,27);line([[-25,-2],[-13,-16]],faint,2);line([[-23,4],[-4,-16]],faint,1.5);
  }else if(art==='orbit'||art==='sun'){
    oval(0,-3,29,29);oval(0,-3,36,13);c.save();c.rotate(-.67);oval(0,-4,37,12);c.restore();oval(0,-3,12,28);
    ellipse(c,0,-3,4,4,ink,null);line([[0,26],[0,33]]);poly([[-20,38],[-13,33],[13,33],[20,38]]);
    if(art==='sun'){for(let i=0;i<12;i++){let a=i*TAU/12;line([[32*Math.cos(a),-3+32*Math.sin(a)],[38*Math.cos(a),-3+38*Math.sin(a)]],ink,.8);}}
  }else{
    oval(0,0,35,35,2);oval(0,0,30,30);ticks(0,0,27,art==='clock'?12:24);oval(0,-41,5,5);
    if(art==='clock'){line([[0,-19],[0,0],[14,8]],ink,2.5);oval(0,0,3,3);}
    else{poly([[-13,20],[-3,-4],[13,-20],[3,4]]);poly([[-13,20],[-3,-4],[3,4]],ink);}
  }
  c.restore();
}
