import {shadows} from './engine.mjs';
const ink='#342e2a', x0=75, y0=95, tw=90, th=55, W=780, H=430;
function rect(c,x,y,w,h,col){c.fillStyle=col;c.fillRect(x,y,w,h);}
function poly(c,pts,col){c.fillStyle=col;c.beginPath();for(const [i,[x,y]] of pts.entries()){if(i===0)c.moveTo(x,y);else c.lineTo(x,y);}c.closePath();c.fill();}
function line(c,x,y,xx,yy,color,width=1){c.strokeStyle=color;c.lineWidth=width;c.beginPath();c.moveTo(x,y);c.lineTo(xx,yy);c.stroke();}
function circle(c,x,y,r,color){c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill();}
function ellipse(c,x,y,rx,ry,color){c.fillStyle=color;c.beginPath();c.ellipse(x,y,rx,ry,0,0,2*Math.PI);c.fill();}
function label(c,s,x,y,size,color){c.font='bold '+size+'px monospace';c.fillStyle=color;c.textAlign='center';c.fillText(s,x,y);}
function scenery(c){
  rect(c,0,0,W,H,'#efd0a3');circle(c,576,50,43,'#e27742');
  for(let i=0;i<9;i++) rect(c,525,31+i*7,102,i%3===0?2:1,'#efd0a3');
  poly(c,[[0,72],[68,61],[96,64],[178,36],[244,72],[332,48],[387,60],[438,40],[518,74],[585,51],[637,62],[726,36],[780,55],[780,104],[0,104]],'#d7ae87');
  poly(c,[[0,79],[66,74],[118,81],[185,65],[242,81],[348,67],[440,77],[504,68],[567,78],[670,61],[780,77],[780,132],[0,132]],'#bd8d6b');
  for(let i=0;i<24;i++){
    const x=i*38-9, y=76-(i*17%14), h=12+(i*13)%17, col=i%3?'#a5795f':'#9b7058';
    rect(c,x,y,29,h,col);rect(c,x-2,y-2,33,3,col);
    if(i%3===1){rect(c,x+17,y-11,6,11,col);rect(c,x+16,y-12,8,2,col);}
    for(let j=0;j<3;j++)rect(c,x+4+j*8,y+4,3,5,'#765e50');
  }
  rect(c,0,94,W,H-94,'#d7b48a');
  for(let i=0;i<330;i++){
    const x=(i*443+91)%W,y=95+(i*151)%(H-95);
    rect(c,x,y,2+(i%8),1,i%2?'#ba9974':'#e7c99e');
  }
  for(let x=-400;x<900;x+=95)line(c,x,430,x+333,95,'#c6a37c',1);
  for(let i=0;i<9;i++)line(c,0,108+i*38,W,108+i*38,'#c6a37c',1);
}
function hatch(c,x,y,reverse,col){
  c.save();c.beginPath();c.rect(x+2,y+2,tw-4,th-4);c.clip();
  for(let k=-th;k<tw+th;k+=8){
    line(c,x+k,y,x+k+(reverse?-th:th),y+th,col,1.5);
  }
  c.restore();
}
function floor(c,x,y,t,shade,p,mode){
  const roof='aSG'.includes(t);
  const [now,next]=shade;
  let col=p%3===1?'#e4bd86':'#edc894';
  let marks='';
  if(roof){col='#54847d';marks='roof';}
  else if(mode==='now'&&now || mode==='next'&&next || mode==='both'&&now&&next){col='#4c6867';marks='shadow';}
  else if(mode==='both'&&(now||next)){col=now?'#b09270':'#d6b28b';marks=now?'now':'next';}
  rect(c,x,y,tw,th,col);
  line(c,x+1,y+1,x+tw-1,y+1,'#fff1',2);
  if(marks==='roof'){
    for(let k=0;k<3;k++)line(c,x+11+k*4,y+th-9,x+16+k*4,y+th-14,'#a9c0a7',1.3);
  }else if(marks==='shadow'){
    hatch(c,x,y,false,'#8ca299'); if(mode==='both')hatch(c,x,y,true,'#718d84');
  }else if(marks){hatch(c,x,y,marks==='next',marks==='now'?'#766c5c':'#a88f70');}
  if(!marks)for(let k=0;k<3;k++){const xx=x+9+(p*17+k*27)%66, yy=y+8+(p*11+k*13)%39;rect(c,xx,yy,2,1,'#ba966e');}
  c.strokeStyle='#635a47';c.lineWidth=1.25;c.strokeRect(x+.5,y+.5,tw-1,th-1);
}
function curb(c,x,y){
  const cols=['#b28e71','#c29d79'];rect(c,x+2,y+3,tw-4,th-5,'#735e51');
  for(let k=0;k<3;k++){for(let j=0;j<2;j++){let xx=x+5+k*27, yy=y+3+j*23;rect(c,xx,yy,25,20,cols[(j+k)%2]);line(c,xx+1,yy+1,xx+23,yy+1,'#dec6a4',2);}}
}
function pillar(c,x,y,h,moving) {
  const b=y+38, top=b-19-h*5;
  ellipse(c,x+1,b+4,24,6,'#463b3355');
  if(moving){
    for(const dx of [-11,12]){circle(c,x+dx,b+5,5,ink);circle(c,x+dx,b+5,2,'#c0ad8d');}
    rect(c,x-20,b-1,40,5,ink);rect(c,x-19,b-3,38,4,'#c8643b');
  }else{
    poly(c,[[x-21,b-4],[x+13,b-4],[x+21,b],[x-13,b]],'#a99876');
    poly(c,[[x-21,b-4],[x-13,b],[x+21,b],[x+21,b+4],[x-13,b+5],[x-21,b]],'#5b5042');
  }
  rect(c,x-12,top+2,24,b-top-3,moving?'#aa5531':'#a68f69');
  rect(c,x+3,top+2,9,b-top-4,moving?'#81472f':'#766b53');
  for(let j=0;j<h;j++) rect(c,x-10,top+8+j*6,10,2,moving?'#f3c78c':'#e2ce9e');
  poly(c,[[x-18,top],[x-9,top-5],[x+17,top-5],[x+19,top],[x+10,top+4],[x-17,top+4]],moving?'#d97543':'#c4ad80');
  line(c,x-17,top+4,x+10,top+4,ink,2);
  if(moving){line(c,x-14,top-1,x+13,top-1,'#f4bd79',2);}
}
function door(c,x,y){
  const b=y+43,top=b-43;
  ellipse(c,x,b+3,24,5,'#252d2b66');
  rect(c,x-17,top+11,34,34,'#e9a468');circle(c,x,top+12,17,'#e9a468');
  rect(c,x-12,top+12,24,32,'#3e3b32');circle(c,x,top+12,12,'#3e3b32');
  rect(c,x-9,top+15,17,28,'#bd5c35');rect(c,x-9,top+14,3,29,'#d9824c');
  circle(c,x+4,b-12,1.7,'#f3d79e');rect(c,x-19,b,38,4,'#d8a374');
  poly(c,[[x-4,top+1],[x,top-3],[x+4,top+1],[x,top+5]],'#863f27');
}
function porter(c,x,y,failed){
  const b=y+43;
  ellipse(c,x,b+3,17,5,'#2d373966');
  if(failed){c.strokeStyle='#a93524';c.lineWidth=3;c.strokeRect(x-21,b-43,43,49);}
  line(c,x-4,b-12,x-7,b+1,ink,5);line(c,x+2,b-11,x+7,b+1,ink,5);
  rect(c,x-11,b,8,3,'#242e2e');rect(c,x+4,b,9,3,'#242e2e');
  poly(c,[[x-5,b-31],[x+4,b-30],[x+8,b-11],[x-9,b-11]],'#eee0af');
  poly(c,[[x-4,b-30],[x+5,b-30],[x+8,b-24],[x,b-24],[x-6,b-16]],'#c25d35');
  rect(c,x-4,b-38,10,9,'#a97353');rect(c,x+4,b-34,4,3,'#c4946c');
  poly(c,[[x-10,b-37],[x-5,b-43],[x+4,b-44],[x+8,b-38],[x+13,b-36],[x-13,b-36]],ink);
  line(c,x-6,b-27,x+7,b-18,'#534d3f',2);
  rect(c,x+3,b-21,12,12,'#333f40');rect(c,x+5,b-19,8,4,'#bc845a');rect(c,x+8,b-18,2,2,'#f4d7a2');
}
export function draw(canvas,level,state,{mode='both',phase=state.phase,failed=false,trialTarget=null}={}){
  const scale=Math.min(2,window.devicePixelRatio||1);
  canvas.width=W*scale;canvas.height=H*scale;
  const c=canvas.getContext('2d');c.scale(scale,scale);scenery(c);
  const base=y0+th*level.height,end=x0+tw*level.width;
  poly(c,[[x0-7,y0],[end+6,y0],[end+6,base+10],[end-9,base+20],[x0-7,base+20]],'#6d5745');
  rect(c,x0-6,base+2,end-x0+12,11,'#9a795a');
  for(let i=0;i<level.width;i++)line(c,x0+i*tw,base+3,x0+i*tw-5,base+12,'#6d5745',2);
  rect(c,x0-5,y0-5,end-x0+10,base-y0+8,'#76644e');
  const now=shadows(level,state.posts,phase),next=shadows(level,state.posts,(phase+1)%8);
  for(let p=0;p<level.field.length;p++){
    const x=x0+p%level.width*tw,y=y0+Math.floor(p/level.width)*th,t=level.field[p];
    floor(c,x,y,t,[now.has(p),next.has(p)],p,mode);
    if(t==='#')curb(c,x,y);
  }
  for(let i=0;i<level.width;i++)label(c,String.fromCharCode(65+i),x0+(i+.5)*tw,base+35,13,'#654d38');
  for(let i=0;i<level.height;i++)label(c,String(i+1),x0-20,y0+(i+.53)*th,13,'#654d38');
  for(let p=0;p<level.field.length;p++){
    const x=x0+(p%level.width+.5)*tw,y=y0+Math.floor(p/level.width)*th;
    if(p===level.goal)door(c,x+(state.p===p?-13:0),y);
    const id=state.posts.indexOf(p);if(id>=0){
      pillar(c,x,y,level.posts[id].h,level.posts[id].movable);
      label(c,String(id+1),x+24,y+45,11,'#3d392f');
    }
    if(p===state.p)porter(c,x+(p===level.goal?13:0),y,failed);
  }
  if(trialTarget!==null){
    const x=x0+trialTarget%level.width*tw+4,y=y0+Math.floor(trialTarget/level.width)*th+4;
    c.strokeStyle='#fff4ce';c.lineWidth=5;c.strokeRect(x,y,tw-8,th-8);
    c.strokeStyle='#2f584e';c.lineWidth=2;c.setLineDash([6,4]);c.strokeRect(x,y,tw-8,th-8);
  }
}
export function hit(canvas,event,level){
  const r=canvas.getBoundingClientRect(),x=Math.floor(((event.clientX-r.left)*W/r.width-x0)/tw),
    y=Math.floor(((event.clientY-r.top)*H/r.height-y0)/th);
  return x<0||x>=level.width||y<0||y>=level.height?-1:y*level.width+x;
}
