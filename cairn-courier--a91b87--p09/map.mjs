import {places,trails} from './engine.mjs';

const W=755,H=412;
const peaks=[[104,17,110,69,110],[345,76,107,70,154],[588,47,116,65,140],[88,359,172,69,111],[437,370,117,83,150],[589,300,70,60,79]];
function ground(x,y) {
  let level=0;
  for(const [cx,cy,sx,sy,height] of peaks) level+=height*Math.exp(-(((x-cx)/sx)**2+((y-cy)/sy)**2));
  return level+7*Math.sin(x*.04+y*.027)+4*Math.sin(x*.064-y*.038);
}
function coast(y) {return 709+20*Math.sin(y*.016)+14*Math.cos(y*.038)-14*Math.sin(y*.062);}
const edgePoints=[[0,0],[1,0],[1,1],[0,1]];
function land(c) {
  c.beginPath(); c.moveTo(0,0);
  for(let y=0;y<=H;y+=2) c.lineTo(coast(y),y);
  c.lineTo(0,H); c.closePath();
}
function makeTerrain() {
  const tile=document.createElement('canvas');tile.width=W*2;tile.height=H*2;
  const c=tile.getContext('2d');c.scale(2,2);
  c.fillStyle='#b2c9bf';c.fillRect(0,0,W,H);
  for(let d=4;d<35;d+=7) {
    c.beginPath();for(let y=0;y<=H;y+=2)c.lineTo(coast(y)+d,y);
    c.strokeStyle='#93afa2';c.lineWidth=.6;c.stroke();
  }
  c.save();land(c);c.fillStyle='#e5e1c6';c.fill();c.clip();
  const step=6;
  for(let y=0;y<H;y+=step) for(let x=0;x<W;x+=step) {
    const h=ground(x,y);
    c.fillStyle='rgba(117,133,93,'+Math.max(0,Math.floor(h/12)*.017)+')';c.fillRect(x,y,step+.2,step+.2);
  }
  for(let level=10;level<195;level+=7) {
    c.beginPath();
    for(let y=0;y<H;y+=step) for(let x=0;x<W;x+=step) {
      const z=edgePoints.map(([dx,dy])=>ground(x+dx*step,y+dy*step));
      if(Math.min(...z)>level || Math.max(...z)<level) continue;
      const hits=[];
      for(let i=0;i<4;i++){
        const j=(i+1)%4;
        if((z[i]<level)===(z[j]<level)) continue;
        const t=(level-z[i])/(z[j]-z[i]);
        hits.push([x+step*(edgePoints[i][0]+t*(edgePoints[j][0]-edgePoints[i][0])),
                   y+step*(edgePoints[i][1]+t*(edgePoints[j][1]-edgePoints[i][1]))]);
      }
      for(let i=1;i<hits.length;i+=2){c.moveTo(...hits[i-1]);c.lineTo(...hits[i]);}
    }
    c.lineWidth=(level-10)%35===0?1.15:.65;c.strokeStyle=(level-10)%35===0?'#9c9b77':'#b8b58d';c.stroke();
  }
  c.beginPath();c.moveTo(-10,274);c.bezierCurveTo(99,259,153,390,223,348);c.bezierCurveTo(297,340,325,255,399,254);c.bezierCurveTo(520,251,495,374,624,293);c.bezierCurveTo(673,259,659,237,725,240);
  c.strokeStyle='#9cbcaf';c.lineWidth=7;c.stroke();c.strokeStyle='#cad7c2';c.lineWidth=2;c.stroke();
  // Forest stands use reproducible scatter, separate from the simulation seed.
  let r=104;function random(){r=(Math.imul(r,1664525)+1013904223)>>>0;return r/4294967296;}
  for(const [cx,cy,rx,ry] of [[52,128,53,45],[313,193,61,30],[402,294,70,34],[612,155,50,21],[279,380,66,17]]) {
    for(let i=0;i<45;i++) {
      const angle=random()*Math.PI*2, rad=Math.sqrt(random());
      const x=cx+Math.cos(angle)*rx*rad,y=cy+Math.sin(angle)*ry*rad,h=3+random()*3;
      c.beginPath();c.moveTo(x-h*.55,y);c.lineTo(x,y-h);c.lineTo(x+h*.55,y);c.moveTo(x,y-h);c.lineTo(x,y+2);
      c.lineWidth=.85;c.strokeStyle='#85947a';c.stroke();
    }
  }
  c.restore();land(c);c.strokeStyle='#829a86';c.lineWidth=1.25;c.stroke();
  for(let x=30;x<W;x+=72){c.beginPath();c.moveTo(x,0);c.lineTo(x,H);c.strokeStyle='#526d5a22';c.lineWidth=.55;c.stroke();}
  for(let y=30;y<H;y+=72){c.beginPath();c.moveTo(0,y);c.lineTo(W,y);c.stroke();}
  return tile;
}
let terrain;
function line(c,a,b,type) {
  const m=places[a],n=places[b],dx=n.x-m.x,dy=n.y-m.y;
  const bend=type==='glen'?.13:-.07;
  c.beginPath();c.moveTo(m.x,m.y);
  c.bezierCurveTo(m.x+dx*.3-dy*bend,m.y+dy*.3+dx*bend,m.x+dx*.68+dy*bend,m.y+dy*.68-dx*bend,n.x,n.y);
}
export function drawMap(canvas,s) {
  terrain??=makeTerrain();
  const width=canvas.clientWidth;
  if(!width) return;
  const dpr=Math.max(1,devicePixelRatio || 1),scale=width/W;
  const mobile=width<515;
  canvas.width=Math.round(width*dpr);canvas.height=Math.round(width*H/W*dpr);
  const c=canvas.getContext('2d');c.scale(canvas.width/W,canvas.height/H);c.drawImage(terrain,0,0,W,H);
  for(const [a,b,type] of trails) {
    line(c,a,b,type);c.setLineDash([]);c.strokeStyle='#eeead3';c.lineWidth=6;c.stroke();
    c.strokeStyle='#566150';c.lineWidth=mobile?3:2.2;c.setLineDash(type==='glen'?[6,4]:[]);c.stroke();
  }
  c.setLineDash([]);
  const offsets={post:[4,-18],kiln:[4,-18],ford:[8,30],hut:[0,-18],tower:[0,-16],mill:[0,30],pier:[-9,-22]};
  for(const [id,p] of Object.entries(places)){
    const mail=s.targets.includes(id)&&!s.receipts.includes(id),you=id===s.place;
    c.save();c.translate(p.x,p.y);c.lineWidth=2;
    c.fillStyle=you?'#aa4524':mail?'#24493d':'#f5f1dc';c.strokeStyle=you?'#f7efda':'#253d31';
    if(mail && !you) c.rotate(Math.PI/4);
    c.beginPath();if(mail&&!you) c.rect(-5.5,-5.5,11,11);else c.arc(0,0,you?8:5,0,Math.PI*2);c.fill();c.stroke();
    if(you){c.beginPath();c.arc(0,0,12,0,Math.PI*2);c.strokeStyle='#a23d1c';c.stroke();}
    c.restore();
    const [ox,oy]=offsets[id],f=mobile?21:17;
    c.font='bold '+f+'px Georgia,serif';c.textAlign='center';c.lineJoin='round';c.strokeStyle='#ece8d1';c.lineWidth=4.5;
    const tx=Math.min(W-c.measureText(p.name).width/2-4,Math.max(c.measureText(p.name).width/2+3,p.x+ox));
    c.strokeText(p.name,tx,p.y+oy);c.fillStyle=you?'#8c361d':'#273c31';c.fillText(p.name,tx,p.y+oy);
  }
  c.fillStyle='#405b4b';c.font='bold 16px Georgia,serif';c.textAlign='center';c.fillText('N',35,27);
  c.beginPath();c.moveTo(35,31);c.lineTo(29,53);c.lineTo(35,48);c.lineTo(41,53);c.closePath();c.fill();
  c.font='italic '+(mobile?15:13)+'px Georgia,serif';c.fillStyle='#617565';c.textAlign='center';c.fillText('Brae Water',332,311);
}
