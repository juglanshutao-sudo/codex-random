import {FREQ_LOW,FREQ_HIGH} from './media.mjs';

const stops=[[0,[27,39,41]],[.12,[34,48,49]],[.3,[70,64,61]],[.50,[142,80,62]],[.7,[218,132,76]],[.88,[250,190,110]],[1,[255,235,177]]];
const palette=Array.from({length:256},(_,i)=>{
  const t=i/255,j=stops.findIndex(p=>p[0]>=t);
  if(j===0)return stops[0][1];
  const [a,c]=stops[j-1],[b,d]=stops[j],u=(t-a)/(b-a);
  return c.map((value,k)=>Math.round(value+(d[k]-value)*u));
});
export function frequencyY(f){return Math.log(FREQ_HIGH/f)/Math.log(FREQ_HIGH/FREQ_LOW);}
export function drawSpectrum(canvas,plot){
  const ctx=canvas.getContext('2d');
  canvas.width=plot.w;canvas.height=plot.h;
  const im=ctx.createImageData(plot.w,plot.h);
  for(let i=0;i<plot.values.length;i++){
    const col=palette[plot.values[i]],pos=i*4;
    im.data[pos]=col[0];im.data[pos+1]=col[1];im.data[pos+2]=col[2];im.data[pos+3]=255;
  }
  ctx.putImageData(im,0,0);ctx.strokeStyle='rgba(197,206,188,.16)';ctx.lineWidth=.55;
  ctx.beginPath();
  for(const f of [80,250,1000,4000]){const y=frequencyY(f)*plot.h;ctx.moveTo(0,y);ctx.lineTo(plot.w,y);}
  for(let i=1;i<4;i++){const x=(plot.w-1)*i/4;ctx.moveTo(x,0);ctx.lineTo(x,plot.h);}
  ctx.stroke();
}

// Three section drawings use the same oblique projection.
export function drawRoom(canvas,id){
  const ctx=canvas.getContext('2d');
  const w=canvas.width,h=canvas.height;ctx.clearRect(0,0,w,h);
  const width=id==='cistern'?84:65,depth=id==='booth'?51:68,height=id==='stair'?67:49;
  const ox=w/2-(width-depth)*.79,oy=h/2+height*.68+(width+depth)*.04;
  function point(x,y,z){return [ox+(x-y)*1.58,oy+(x+y-(width+depth)*.48)*.57-z*1.39];}
  function path(points,fill,stroke='#485849',line=1.7,close=false){
    ctx.beginPath();points.forEach((p,i)=>{const q=point(...p);if(i)ctx.lineTo(...q);else ctx.moveTo(...q);});
    if(close)ctx.closePath();if(fill){ctx.fillStyle=fill;ctx.fill();}
    ctx.lineWidth=line;ctx.strokeStyle=stroke;ctx.stroke();
  }
  path([[0,0,0],[width,0,0],[width,depth,0],[0,depth,0]],'#cbd1b9','#5b6957',2,true);
  if(id==='cistern'){
    const archDepth=depth*.84;
    const arch=(y)=>Array.from({length:31},(_,i)=>{const a=Math.PI*i/30;return [width/2*(1-Math.cos(a)),y,12+height*.88*Math.sin(a)];});
    for(let i=0;i<=5;i++)path(arch(archDepth*i/5),null,'#546450',i===0?2.5:1.3);
    for(let j=0;j<=6;j++){const a=Math.PI*j/6,x=width/2*(1-Math.cos(a)),z=12+height*.88*Math.sin(a);path([[x,0,z],[x,archDepth,z]],null,'#7e8c72',1);}
    for(const y of [0,archDepth])for(const x of [0,width])path([[x,y,0],[x,y,12]],null);
  }else{
    path([[0,depth,0],[0,0,0],[0,0,height],[0,depth,height]],'#d2d8c2','#4c604e',1.7,true);
    path([[0,0,0],[width,0,0],[width,0,height],[0,0,height]],'#e0e1cb','#4c604e',1.7,true);
    if(id==='stair'){
      const n=10;
      const side=[];
      for(let i=0;i<n;i++){
        const x=width*(.1+.75*i/n),end=width*(.1+.75*(i+1)/n),z=height*.82*(i+1)/n;
        side.push([x,depth*.79,z],[end,depth*.79,z]);
        path([[x,depth*.79,z],[x,depth*.32,z],[end,depth*.32,z],[end,depth*.79,z]],'#d0d3ba','#687960',1,true);
      }
      side.push([width*.85,depth*.79,0],[width*.1,depth*.79,0]);path(side,'#a8b499','#50634d',1.5,true);
    }else{
      for(let i=1;i<8;i++){
        const x=width*i/8,y=depth*i/8;
        path([[x,0,0],[x,0,height]],null,'#7b876b',1);path([[0,y,0],[0,y,height]],null,'#899478',1);
      }
      for(let i=1;i<6;i++)path([[0,depth*i/6,0],[width,depth*i/6,0]],null,'#899478',1);
    }
  }
  path([[0,depth+7,0],[width,depth+7,0]],null,'#a3603d',1.5);
  for(const x of [0,width])path([[x,depth+4,0],[x,depth+10,0]],null,'#a3603d',1.5);
}
