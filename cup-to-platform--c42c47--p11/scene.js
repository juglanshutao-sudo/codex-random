/* Original canvas scenery, all positions in side-elevation artwork units. */
(function(host){
function paint(canvas,level,s){
  const rect=canvas.getBoundingClientRect(),dpr=Math.min(2,devicePixelRatio||1);
  const width=Math.round(rect.width*dpr),height=Math.round(rect.height*dpr);
  if(canvas.width!==width||canvas.height!==height){canvas.width=width;canvas.height=height;}
  const g=canvas.getContext('2d'),scale=height/300,W=width/scale;
  g.setTransform(scale,0,0,scale,0,0);g.lineCap='round';g.lineJoin='round';
  const ink='#123d39',brass='#cfac6c',paper='#f4e8c0',glass='#dce1c7';
  const path=(pts,c,close=false,stroke=null,lw=1)=>{g.beginPath();pts.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));if(close)g.closePath();if(c){g.fillStyle=c;g.fill();}if(stroke){g.strokeStyle=stroke;g.lineWidth=lw;g.stroke();}};
  const line=(x,y,X,Y,c,l=1)=>path([[x,y],[X,Y]],null,false,c,l);
  const box=(x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(x,y,w,h);};
  const circle=(x,y,r,c)=>{g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fill();};
  const ellipse=(x,y,rx,ry,c)=>{g.fillStyle=c;g.beginPath();g.ellipse(x,y,rx,ry,0,0,Math.PI*2);g.fill();};
  const rr=(x,y,w,h,r,fill,stroke)=>{g.beginPath();g.roundRect(x,y,w,h,r);if(fill){g.fillStyle=fill;g.fill();}if(stroke){g.strokeStyle=stroke;g.lineWidth=2;g.stroke();}};
  const seed=i=>{let n=Math.sin(i*391.7+level.target*12.2)*46240.67;return n-Math.floor(n);};
  const sky=g.createLinearGradient(0,0,0,245);sky.addColorStop(0,'#173f3b');sky.addColorStop(.59,'#548175');sky.addColorStop(1,'#c4bc8b');box(0,0,W,300,sky);
  for(let i=0;i<W/5;i++){const x=seed(i+1)*W,y=seed(900+i)*145,r=seed(1020+i)*1.1+.28;circle(x,y,r,'#e9deb6');if(i%12===0){line(x-3,y,x+3,y,'#ded7ad',.6);line(x,y-3,x,y+3,'#ded7ad',.6);}}
  const mx=W*.64,my=62;circle(mx,my,31,'#efe0a4');
  for(let i=0;i<40;i++){const x=mx+(seed(i+3)-.5)*52,y=my+(seed(i+11)-.5)*52;if(Math.hypot(x-mx,y-my)<25)circle(x,y,seed(i+4)*2+.4,'#e8d69a');}
  // Angular ridgelines share the same points with their lit rock faces.
  for(let layer=0;layer<3;layer++){
    const gap=[90,68,52][layer],base=[133,160,186][layer],vertical=[73,65,42][layer];
    const offset=-(s.x*(layer+1)*2%gap);
    let pts=[];for(let j=-2;j<W/gap+3;j++)pts.push([j*gap+offset,base-(j%2===0?.2:.5)*vertical-seed(j+80+layer*40)*vertical*.55]);
    const colors=['#77998a','#497c70','#28594f'];path([...pts,[W+200,232],[-200,232]],colors[layer],true);
    for(let i=1;i<pts.length-1;i++){let [x,y]=pts[i],[nx,ny]=pts[i+1];if(ny<=y)continue;
      path([[x,y],[nx,ny],[x+gap*.31,y+36],[x+gap*.36,y+19]],['#9aac93','#639082','#3f7061'][layer],true);
      for(let k=1;k<5;k++)line(x+gap*.08*k,y+(ny-y)*k*.08+4,x+gap*.07*k-2,y+12+k*3,['#8da68e','#669080','#467464'][layer],.8);
    }
  }
  function pine(x,y,h,c){line(x,y-h,x,y,c,1.8);for(let i=1;i<=4;i++){const q=i/5;path([[x,y-h+h*q*.55],[x-h*(.04+q*.21),y-h+h*(q+.17)],[x,y-h+h*(q+.105)],[x+h*(.04+q*.21),y-h+h*(q+.16)]],c,true);}}
  for(let i=-1;i<W/11+2;i++)pine(i*12-s.x*2%12,200+seed(i+7)*9,16+seed(i+4)*36,'#244e44');
  // Panel seams, brass screws and faint glints locate the scenery beyond the carriage glass.
  for(const ratio of [.48,.83]){
    const x=W*ratio;
    box(x-3,0,6,203,'#304d40');box(x+2,0,1.2,203,'#b2ad7d');
    for(const y of [11,191]){circle(x,y,1.4,'#cfbe86');line(x-.6,y,x+.6,y,'#5e6650',.5);}
  }
  box(0,0,W,4,'#354d40');box(0,4,W,1,'#b2ab7f');
  // Train window sill, painted rail and the polished wood floor.
  box(0,202,W,5,'#122f2c');box(0,207,W,3,'#c2b489');box(0,210,W,24,'#37584a');
  for(let x=0;x<W+100;x+=90){box(x+7,215,75,14,'#2c4c40');line(x+8,215,x+80,215,'#637665',1);}
  box(0,234,W,4,'#b49564');box(0,238,W,62,'#77664e');
  for(let i=0;i<6;i++)line(0,241+i*i*2.4,W,241+i*i*2.4,i%2?'#a58d68':'#655842',1.4);
  for(let i=0;i<13;i++)line(i*W/10-50,238,i*W/8-90,300,'#514c3c',1);
  // Fixed brass table and reading lamp at the requested destination.
  const desk=W*.91;box(desk-41,212,78,7,'#b79a66');box(desk-43,210,82,4,paper);box(desk-26,219,5,39,ink);box(desk+25,219,5,39,ink);
  line(desk+18,208,desk+18,173,brass,3);ellipse(desk+18,207,11,2.6,ink);path([[desk+8,151],[desk+23,151],[desk+32,174],[desk+1,174]],'#f2d797',true,'#797953',1);
  box(desk-33,193,23,16,ink);g.fillStyle=paper;g.font='bold 11px monospace';g.textAlign='center';g.fillText(level.table,desk-21,205);
  // Trolley is keyed to track progress. Beyond the visible rail it parks at an edge.
  const progress=Math.max(-.27,Math.min(1.19,s.x/level.target));
  const cartScale=W<650?.88:1.06;
  const start=W*.27,end=desk-43-74*cartScale-4,cx=start+(end-start)*progress,cy=221;
  g.save();g.translate(cx,cy);g.scale(cartScale,cartScale);
  ellipse(0,51,93,6,'#524c3a');
  for(const x of [-55,55]){line(x,29,x,43,brass,5);circle(x,45,9,'#153b34');circle(x,45,5,'#a99c79');circle(x,45,2,'#324e3e');}
  for(const x of [-65,65]){line(x,-38,x,32,brass,4);line(x+2,-38,x+2,32,'#776c4e',1);}
  line(-66,-35,-77,-51,brass,4);line(-77,-51,-87,-51,brass,4);
  rr(-73,-40,146,8,3,'#e1c485',ink);rr(-69,-32,138,59,4,'#224e43',brass);
  rr(-62,-26,124,47,3,null,'#8b9e7a');rr(-55,-22,110,39,2,null,'#6b836c');
  ellipse(0,-3,21,13,'#c9ae76');ellipse(0,-3,18,10,'#305c48');
  // A pair of tea leaves, hand-drawn railway seal.
  path([[-9,-2],[-6,-8],[0,-5],[2,0]],'#dfcd93',true);path([[0,2],[4,-6],[12,-8],[9,-1]],'#dfcd93',true);line(-7,3,9,-5,'#f1e0ad',1);
  for(const x of [-49,49]){circle(x,-16,1.4,brass);circle(x,12,1.4,brass);}
  rr(-72,25,144,6,2,'#cdb482',ink);
  // Stack of saucers and a handled cup in section; its free surface reads the actual state.
  for(let j=0;j<3;j++){ellipse(-42,-42-j*2.5,19,3,glass);line(-55,-41-j*2.5,-29,-41-j*2.5,'#839783',1);}
  const cupX=11,wide=level.table==='07'?43:level.table==='09'?28:35,depth=level.table==='09'?57:47,rim=-42-depth;
  g.strokeStyle=paper;g.lineWidth=5;g.beginPath();g.ellipse(cupX+wide,rim+16,11,11,0,0,Math.PI*2);g.stroke();
  const profile=()=>{g.beginPath();g.moveTo(cupX-wide,rim);g.lineTo(cupX+wide,rim);g.quadraticCurveTo(cupX+wide-2,-48,cupX+wide*.46,-44);g.lineTo(cupX-wide*.46,-44);g.quadraticCurveTo(cupX-wide+3,-48,cupX-wide,rim);g.closePath();};
  profile();g.fillStyle='#dae2c8';g.fill();g.save();profile();g.clip();
  const surf=-44-(depth-2)*s.fill,dy=s.slope*(depth-2);
  path([[cupX-wide,surf+dy],[cupX+wide,surf-dy],[cupX+wide,-39],[cupX-wide,-39]],level.color,true);
  line(cupX-wide,surf+dy,cupX+wide,surf-dy,'#fff0b4',2.5);
  for(let i=0;i<3;i++)line(cupX-wide+5+i*2,rim+5,cupX-wide+11+i*2,-51,'#faeac177',1);
  g.restore();profile();g.strokeStyle=paper;g.lineWidth=3;g.stroke();line(cupX-wide-2,rim,cupX+wide+2,rim,paper,2.6);
  ellipse(cupX,-42,wide*.85,2.4,paper);
  if(s.lost>.001){const side=s.slope<0?-1:1,x=cupX+side*(wide+5);for(let i=0;i<3;i++){const q=(s.tick*.022+i*.36)%1;if(Math.abs(s.slope)+s.fill>.985)ellipse(x+q*8*side,rim+q*q*39,1.6,2.6,level.color);}}
  g.restore();
}
host.paintTeaScene=paint;
})(globalThis);
