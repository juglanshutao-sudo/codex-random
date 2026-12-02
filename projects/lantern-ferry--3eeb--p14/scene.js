// A deterministic woodcut landscape drawn in logical units. All marks are original.
(function(){
const canvas=document.getElementById('river');
const ctx=canvas.getContext('2d');
const W=1440,H=348,water=237;
function draw(shore=0,bell=0){
  const d=Math.min(devicePixelRatio||1,2);
  canvas.width=W*d; canvas.height=H*d;
  ctx.setTransform(d,0,0,d,0,0);
  let seed=52177;const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
  const poly=(pts,fill)=>{ctx.fillStyle=fill;ctx.beginPath();pts.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();ctx.fill()};
  const line=(x,y,x2,y2,color,width=1)=>{ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x2,y2);ctx.stroke()};
  const disk=(x,y,r,color)=>{ctx.fillStyle=color;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill()};
  const grad=ctx.createLinearGradient(0,0,0,H);grad.addColorStop(0,'#273e44');grad.addColorStop(.65,'#829d91');grad.addColorStop(1,'#254746');ctx.fillStyle=grad;ctx.fillRect(0,0,W,H);
  const mx=1005+Math.min(bell,14)*2,my=78;
  disk(mx,my,45,'#e7c58b');ctx.save();ctx.beginPath();ctx.arc(mx,my,45,0,7);ctx.clip();
  for(let i=0;i<1500;i++){const x=mx-45+90*rand(),y=my-45+90*rand();line(x,y,x+2+rand()*7,y,'#b5a67a40',.65)}
  ctx.restore();
  // Long, angular ridges overlap engraving strokes clipped against each profile.
  function ridge(points,base,shade,texture){
    const path=new Path2D();path.moveTo(-8,H);points.forEach(p=>path.lineTo(...p));path.lineTo(W+8,H);path.closePath();ctx.fillStyle=base;ctx.fill(path);
    ctx.save();ctx.clip(path);for(let i=0;i<texture;i++){const x=rand()*W,y=rand()*H,l=1+rand()*17;line(x,y,x+l*1.8,y-l,shade,.75)}ctx.restore();
  }
  ridge([[-5,171],[57,148],[127,165],[223,129],[311,151],[403,120],[440,126],[530,99],[620,143],[713,104],[742,109],[829,64],[861,63],[929,116],[978,135],[1070,85],[1092,86],[1178,141],[1251,99],[1271,102],[1370,53],[1445,82]],'#698781','#b2b8a645',4600);
  ridge([[-5,140],[42,118],[163,173],[233,158],[309,189],[375,183],[452,154],[480,159],[553,121],[598,133],[639,158],[676,153],[737,177],[793,163],[846,179],[910,145],[952,150],[1027,124],[1073,142],[1140,120],[1163,127],[1216,83],[1245,91],[1297,60],[1332,69],[1396,41],[1445,39]],'#486a66','#abc0a84a',5100);
  ridge([[-5,145],[36,150],[88,175],[164,184],[213,198],[285,191],[392,213],[487,199],[582,211],[665,195],[746,206],[837,184],[866,185],[946,160],[984,174],[1067,154],[1152,162],[1231,118],[1271,122],[1340,98],[1445,120]],'#355a57','#92a99839',4200);
  const wg=ctx.createLinearGradient(0,water-36,0,H);wg.addColorStop(0,'#73968a');wg.addColorStop(1,'#284d4c');ctx.fillStyle=wg;ctx.fillRect(0,water-36,W,H);
  for(let i=0;i<1850;i++){const y=water-36+rand()*154,x=rand()*W; const drift=rand()*30;line(x,y,x+drift,y+(rand()-.5),i%3?'#b3bf9d58':'#234a4980',.5+rand()*.7)}
  for(let i=0;i<145;i++){const y=207+rand()*136,spread=8+(y-202)*.85,x=mx+(rand()-.5)*spread;line(x,y,x+4+rand()*17,y,'#dcc68a88',.8)}
  function pine(x,y,h){
    line(x,y,x+1,y-h,'#254a44',2);for(let j=0;j<5;j++){const yy=y-h+j*h*.13,ww=h*(.09+j*.025);poly([[x,yy-2],[x-ww,yy+h*.31],[x-ww*.27,yy+h*.27],[x,yy+h*.32],[x+ww,yy+h*.29]],'#294c45')}
  }
  for(let i=0;i<80;i++){const x=1130+rand()*330;pine(x,194-(x-1130)*.14,7+rand()*25)}
  poly([[1090,210],[1164,183],[1222,181],[1320,163],[1450,157],[1450,201],[1300,200],[1230,207]],'#2b524b');
  // Timber watch-house on the destination bank.
  ctx.fillStyle='#233f3b';ctx.fillRect(1210,158,28,30);poly([[1201,160],[1216,150],[1224,139],[1234,151],[1249,160],[1231,162]],'#243f3c');
  ctx.fillStyle='#dec28b';ctx.fillRect(1217,166,4,8);ctx.fillRect(1225,166,4,8);
  for(let i=0;i<6;i++){let x=809+i*14,y=76+Math.abs(i-2)*2+rand()*4;line(x-4,y-2,x,y,'#465c54');line(x,y,x+3,y-3,'#465c54')}
  // Timber landing and rushes in the near bank.
  poly([[-5,258],[65,244],[113,250],[185,235],[244,250],[280,254],[318,277],[237,284],[174,299],[-5,326]],'#233f3b');
  for(let i=0;i<160;i++){const x=rand()*265,y=250+rand()*32,h=7+rand()*30;line(x,y,x-5-rand()*8,y-h,'#263e37',.9);if(i%6===0)line(x-7,y-h,x-9,y-h-5,'#4b5946',2)}
  for(const [x,y] of [[318,271],[402,270],[333,278],[416,278]])line(x,y-5,x,y+18,'#263d37',4);
  poly([[279,258],[395,259],[430,272],[298,272]],'#485344');
  for(let i=0;i<11;i++)line(285+i*10,259,298+i*10,271,'#2c4038',1);
  const x=shore?1070:715,y=265;
  ctx.save();ctx.translate(x,y);if(shore)ctx.scale(-1,1);
  poly([[-63,-12],[-29,-4],[36,-4],[64,-15],[57,-3],[39,5],[-41,5],[-56,0]],'#203a35');line(-54,-8,51,-7,'#aa936b',1.8);
  poly([[-31,-9],[-23,-28],[-12,-34],[1,-31],[14,-12]],'#988464');
  for(let i=0;i<6;i++)line(-28+i*6,-12,-22+i*5,-28,'#675f49',1);
  line(33,-10,33,-46,'#253a34',2);line(33,-46,20,-46,'#253a34',1.6);line(21,-46,21,-41,'#354638',1);
  disk(21,-35,8,'#e9b7622b');ctx.fillStyle='#efd69c';ctx.fillRect(18,-39,6,9);line(18,-39,24,-39,'#766748',1);
  line(-48,-6,-59,-31,'#243730',3);disk(-59,-35,3.5,'#263c34');poly([[-67,-34],[-59,-41],[-51,-34]],'#243c34');
  line(-56,-22,-86,6,'#253c32',1.8);ctx.restore();
  const g=ctx.createLinearGradient(0,0,W*.6,0);g.addColorStop(0,'#152e30e3');g.addColorStop(.7,'#172e3033');g.addColorStop(1,'#172e3000');ctx.fillStyle=g;ctx.fillRect(0,0,W,H);
  for(let i=0;i<8500;i++){let x=rand()*W,y=rand()*H;ctx.fillStyle=i%2?'#ffffff0b':'#10262310';ctx.fillRect(x,y,1.2,.8)}
}
window.drawRiver=draw;
})();
