/* Original woodcut studies, drawn directly from geometric curves. */
'use strict';
const Art = (() => {
  function curve(c, points, close=false) {
    c.beginPath(); c.moveTo(points[0],points[1]);
    for (let i=2;i<points.length;i+=6) c.bezierCurveTo(...points.slice(i,i+6));
    if (close) c.closePath();
  }
  function strokePath(c,points) {
    c.beginPath(); points.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y)); c.stroke();
  }
  function fossil(c,id,x,y,size,ink,matte) {
    c.save(); c.translate(x,y); c.scale(size/100,size/100);
    c.strokeStyle=ink; c.fillStyle=matte; c.lineWidth=2.4; c.lineCap='round'; c.lineJoin='round';
    if(id===0) {
      c.rotate(-0.42);
      curve(c,[0,-44,22,-43,34,-22,28,-2,26,24,14,42,0,46,-15,44,-28,23,-29,-4,-31,-22,-22,-42,0,-44],true); c.fill(); c.stroke();
      curve(c,[-27,-13,-21,-35,20,-35,27,-13]); c.stroke();
      for(let side of [-1,1]) {
        curve(c,[0,-34,9*side,-36,12*side,-27,10*side,-18,21*side,-12,24*side,-9,30*side,-8]); c.stroke();
        c.beginPath();c.ellipse(15*side,-24,2.9,4.2,side*.4,0,Math.PI*2);c.fillStyle=ink;c.fill();c.fillStyle=matte;
        for(let j=0;j<10;j++) {
          const yy=-11+j*5,ww=27*Math.sqrt(Math.max(0.08,1-Math.pow((yy+4)/48,2)));
          curve(c,[side*7,yy,side*14,yy+4,side*(ww-4),yy+4,side*ww,yy-2]); c.stroke();
        }
      }
      for(let j=0;j<11;j++){ const yy=-16+j*5; curve(c,[-6,yy,-3,yy+3,3,yy+3,6,yy]); c.stroke(); }
      curve(c,[-7,-17,-11,2,-5,29,0,39,6,28,10,2,7,-17]);c.stroke();
    } else if(id===1) {
      c.rotate(.1);
      function point(t) {const r=2.1*Math.exp(.235*t);return [r*Math.cos(t),r*Math.sin(t)*.91];}
      const end=12.95, points=[];for(let t=0;t<=end;t+=.075)points.push(point(t));
      const last=point(end);points.push(last);c.beginPath();points.forEach(([a,b],i)=>i?c.lineTo(a,b):c.moveTo(a,b)); c.lineTo(last[0]*.5,last[1]*.5);c.fill();c.stroke();
      for(let t=2;t<end;t+=.25){
        const [x1,y1]=point(t),[x2,y2]=point(t-.13),[x3,y3]=point(t+.06);
        curve(c,[x1*.36,y1*.36,x2*.58,y2*.58,x3*.77,y3*.77,x1,y1]);c.lineWidth=t>9?1.8:1.2;c.stroke();
      }
      c.lineWidth=2.7;strokePath(c,points);
    } else {
      c.rotate(.45);curve(c,[-3,45,-2,18,-4,-13,2,-46]);c.stroke();
      for(let j=0;j<9;j++)for(let side of [-1,1]){
        const yy=30-j*8,w=(1-Math.pow((j-2)/9,2))*29;
        const tip=yy-14-j*.55, base=yy+(side===1?2:0);
        curve(c,[-2,base,side*w*.32,base-2,side*w*.86,tip+5,side*w,tip,side*w*.64,base+7,side*w*.25,base+4,-2,base],true);
        c.fill();c.stroke();c.lineWidth=1;strokePath(c,[[-2,base],[side*w*.8,tip+4]]);c.lineWidth=1.8;
      }
    }
    c.restore();
  }
  function stone(c,size,seed) {
    const r=Bedding.rng('texture-'+seed); c.save();c.scale(size/600,size/600);
    const bg=c.createLinearGradient(0,0,560,640);bg.addColorStop(0,'#575a50');bg.addColorStop(.38,'#454a43');bg.addColorStop(1,'#333c36');c.fillStyle=bg;c.fillRect(0,0,600,600);
    for(let j=0;j<210;j++){
      const base=r()*870-120, tilt=30+r()*85,phase=r()*14;
      c.beginPath();let points=[];for(let x=-20;x<630;x+=8){const y=base-x*tilt/600+7*Math.sin(x/83+phase)+4*Math.sin(x/38+.4*phase)+r()*3;points.push([x,y]);}
      c.strokeStyle=r()>.45?'rgba(225,213,177,'+(r()*.08+.01)+')':'rgba(14,24,18,'+(r()*.10+.015)+')';c.lineWidth=.35+r()*4;strokePath(c,points);
    }
    for(let j=0;j<19000;j++){
      const x=r()*600,y=r()*600; c.fillStyle=r()>.49?'rgba(235,223,188,'+(r()*.2)+')':'rgba(10,14,12,'+(r()*.22)+')';
      c.fillRect(x,y,.3+r()*2.1,.4+r()*1.25);
    }
    for(let j=0;j<58;j++){
      let x=r()*630-15,y=r()*600; const pts=[[x,y]];let len=12+r()*58;
      for(let k=0;k<len;k++){x+=r()*4;y+=r()*3.7-2;pts.push([x,y]);}
      c.lineWidth=r()+.35;c.strokeStyle='rgba(237,218,175,'+(.04+r()*.12)+')';strokePath(c,pts);
    }
    c.restore();
  }
  function icon(canvas,id,ink='#504a3d') {
    canvas.width=160;canvas.height=160;
    const c=canvas.getContext('2d');fossil(c,id,78,79,145,ink,'#e8debf');
  }
  return {stone,fossil,icon};
})();
