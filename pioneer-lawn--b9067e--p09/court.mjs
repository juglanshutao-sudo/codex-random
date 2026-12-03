import {TAGS,reach,landings,coord} from './engine.mjs';
const W=780,H=480, X=74,Y=64,DX=79,DY=58;
const pos=p=>[X+(p%9)*DX,Y+Math.floor(p/9)*DY];
const hues=[['#9dddff','#367fa8','#24526d'],['#ffada0','#cc5044','#82382d'],['#ffe9a0','#e6b644','#9e7628'],['#999c8e','#51574a','#30362f']];
const turf={};
function makeTurf(small){
  const c=document.createElement('canvas'); c.width=W*2;c.height=H*2;
  const g=c.getContext('2d');g.scale(2,2);
  g.fillStyle='#345b3f';g.fillRect(0,0,W,H);
  const lawn=g.createLinearGradient(0,0,W,H);lawn.addColorStop(0,'#5b8050');lawn.addColorStop(.55,'#4d784c');lawn.addColorStop(1,'#3d6544');g.fillStyle=lawn;g.fillRect(19,16,W-38,H-32);
  for(let i=0;i<10;i++){g.fillStyle=i%2?'#24492c14':'#cbd39c0f';g.fillRect(21+i*74,17,74,H-34);}
  let seed=8573;
  function rand(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296;}
  for(let i=0;i<17000;i++){
    const x=rand()*W,y=rand()*H;
    g.strokeStyle=rand()>.52?'#f4efb318':'#1b381b19';g.lineWidth=.65;g.beginPath();g.moveTo(x,y);g.lineTo(x+rand()*2-1,y-1.2-rand()*2.8);g.stroke();
  }
  g.lineWidth=1.7;g.strokeStyle='#e1e1b7b0';g.strokeRect(29,24,W-58,H-48);
  g.lineWidth=.65;g.strokeStyle='#cadbb890';g.strokeRect(19,15,W-38,H-30);
  g.fillStyle='#e6efc8cf';g.font=small?'700 19px Arial':'600 12px Arial';g.textAlign='center';g.textBaseline='middle';
  for(let col=0;col<9;col++) g.fillText(String.fromCharCode(65+col),X+DX*col,39);
  for(let row=0;row<7;row++) g.fillText(String(1+row),43,Y+DY*row);
  g.fillStyle='#dbe9bb6b';
  for(let cell=0;cell<63;cell++){const [x,y]=pos(cell);g.beginPath();g.arc(x,y,1.65,0,Math.PI*2);g.fill();}
  // Four corner pegs and their cloth pennants, drawn in court colours.
  for(const [x,y,col] of [[29,24,'#9acde6'],[751,24,'#e49681'],[751,456,'#d8d8b7'],[29,456,'#edcc77']]){
    const sign=x<100?1:-1;
    g.strokeStyle='#e6d8a6';g.lineWidth=1.7;g.beginPath();g.moveTo(x,y+4);g.lineTo(x,y-10);g.stroke();
    g.fillStyle=col;g.beginPath();g.moveTo(x,y-10);g.lineTo(x+sign*11,y-8);g.lineTo(x,y-3);g.fill();
  }
  return c;
}
function line(g,x1,y1,x2,y2,col,width,dashes=[]){
  g.save();g.strokeStyle=col;g.lineWidth=width;g.setLineDash(dashes);g.beginPath();g.moveTo(x1,y1);g.lineTo(x2,y2);g.stroke();g.restore();
}
function circle(g,x,y,r,col,width=0,dashes=[]){
  g.save();g.beginPath();g.arc(x,y,r,0,2*Math.PI);g.setLineDash(dashes);
  if(width){g.lineWidth=width;g.strokeStyle=col;g.stroke();}else{g.fillStyle=col;g.fill();}g.restore();
}
function arch(g,entry,depart,index,score){
  const [x1,y1]=pos(entry),[x2,y2]=pos(depart);
  const theta=Math.atan2(y2-y1,x2-x1), seen=index<score,active=index===score;
  const mx=(x1+x2)/2,my=(y1+y2)/2,col=seen?'#b2c5a2':active?'#ffdf8c':'#e6e6cf';
  g.save();g.translate(mx,my);g.rotate(theta);
  line(g,-25,0,24,0,active?'#fff1b6':'#dfe6c69c',active?2.4:1.6,[4,4]);
  line(g,20,-4,25,0,col,2);line(g,25,0,20,4,col,2);
  // Top-down arch posts straddle the indicated direction of travel.
  g.save();g.shadowColor='#17321b99';g.shadowBlur=3;g.shadowOffsetY=3;
  g.lineWidth=4.5;g.strokeStyle=col;g.lineCap='round';g.beginPath();g.moveTo(3,-11);g.quadraticCurveTo(-4,-12,-4,-7);g.lineTo(-4,7);g.quadraticCurveTo(-4,12,3,11);g.stroke();g.restore();g.restore();
  const lx=mx+(Math.abs(y1-y2)>0?18:4),ly=my-(Math.abs(y1-y2)>0?2:23);
  circle(g,lx,ly,8.7,active?'#f4d88a':seen?'#a2bd95':'#d9e2c6');
  g.textAlign='center';g.textBaseline='middle';g.fillStyle='#34503a';g.font='bold 12px Georgia';g.fillText(seen?'✓':String(index+1),lx,ly+.5);
}
function ball(g,x,y,i,r){
  g.save();g.shadowColor='#19351ed9';g.shadowOffsetX=2.4;g.shadowOffsetY=4;g.shadowBlur=5;
  const gradient=g.createRadialGradient(x-r*.4,y-r*.45,1,x,y,r);
  hues[i].forEach((c,k)=>gradient.addColorStop(k===0?0:k===1?.65:1,c));circle(g,x,y,r,gradient);g.restore();
  circle(g,x,y,r-.6,'#f1eaca66',1.1);
  g.textAlign='center';g.textBaseline='middle';g.fillStyle=i===2?'#493b18':'#fff7e7';g.font='bold '+Math.round(r*.98)+'px Georgia';g.fillText(TAGS[i],x,y+1);
}
export function drawCourt(canvas,s,{role=null,draft={},last=null}={}){
  const g=canvas.getContext('2d');
  g.setTransform(canvas.width/W,0,0,canvas.height/H,0,0);const small=canvas.getBoundingClientRect().width<520; turf[small]??=makeTurf(small);g.drawImage(turf[small],0,0,W,H);
  s.hoops.forEach(([a,b],i)=>arch(g,a,b,i,s.score));
  if(last && last.old && last.action.kind==='split'){
    const origin=pos(last.old.balls[last.old.target]);
    for(const [end,col] of [[last.action.blue,'#c4e5f391'],[last.action.other,'#ffedb78c']]) line(g,...origin,...pos(end),col,1.6,[3,5]);
  }
  if(s.phase==='croquet'&&role){
    const options=landings(s,role,role==='blue'?draft.other:draft.blue);
    for(const cell of options){const [x,y]=pos(cell);circle(g,x,y,12,'#d8eac32e');circle(g,x,y,12,'#e4efc1d9',1.8,[3,3]);}
    const origin=pos(s.balls[s.target]);
    for(const [name,i] of [['blue',0],['other',s.target]]){
      if(draft[name]==null) continue;
      const dst=pos(draft[name]);line(g,...origin,...dst,'#fcf2bb',2,[4,4]);ball(g,...dst,i,9);
    }
  }
  for(let i=0;i<4;i++){
    if(s.phase==='croquet' && i===0)continue;
    let [x,y]=pos(s.balls[i]);
    if(s.phase==='shot'&&i>0&&reach(s,i)){
      circle(g,x,y,22,'#f2ecc1cc',1.8,[4,4]);line(g,...pos(s.balls[0]),x,y,'#e7eabc83',1.2,[3,5]);
    }
  }
  for(let i=0;i<4;i++){
    let [x,y]=pos(s.balls[i]);
    if(s.phase==='croquet' && i===0){x-=9;y+=4;}
    if(s.phase==='croquet' && i===s.target){x+=9;y-=3;}
    if(i===0)circle(g,x,y,19.5,'#cde4e4aa',1.4);
    ball(g,x,y,i,small?19:15);
  }
}
export function pointed(canvas,event){
  const rect=canvas.getBoundingClientRect(),x=(event.clientX-rect.left)*W/rect.width,y=(event.clientY-rect.top)*H/rect.height;
  const col=Math.round((x-X)/DX),row=Math.round((y-Y)/DY);
  if(col<0||col>8||row<0||row>6||Math.abs(x-X-col*DX)>DX*.48||Math.abs(y-Y-row*DY)>DY*.49)return null;
  return row*9+col;
}
