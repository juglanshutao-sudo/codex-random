"use strict";
// Original cut-paper figures in stage coordinates. Every plate is drawn from game state.
function drawStage(canvas,s,phase=1) {
  const ctx=canvas.getContext("2d"), box=canvas.getBoundingClientRect();
  if(!ctx||!box.width||!box.height)return;
  const w=box.width,h=box.height,dpr=Math.min(window.devicePixelRatio||1,2);
  const dw=Math.round(w*dpr),dh=Math.round(h*dpr);
  if(canvas.width!==dw||canvas.height!==dh){canvas.width=dw;canvas.height=dh;}
  ctx.setTransform(dpr,0,0,dpr,0,0);
  const c=ctx;
  const colors={wall:"#285c60",deep:"#143c43",light:"#f8d792",red:"#b95a47",ink:"#18393d",wood:"#8b5a46"};
  const floor=h*.79,unit=h/242,n=s.plates.length;
  const xAt=(i)=>w*(i+.5)/n;
  function shape(points,fill,stroke,width=1,closed=true){
    c.beginPath();c.moveTo(...points[0]);for(const p of points.slice(1))c.lineTo(...p);
    if(closed)c.closePath();if(fill){c.fillStyle=fill;c.fill();}if(stroke){c.strokeStyle=stroke;c.lineWidth=width;c.stroke();}
  }
  function line(points,color,width){shape(points,null,color,width,false);}
  function oval(x,y,rx,ry,fill,stroke,width=1,rot=0){
    c.beginPath();c.ellipse(x,y,rx,ry,rot,0,Math.PI*2);
    if(fill){c.fillStyle=fill;c.fill();}if(stroke){c.lineWidth=width;c.strokeStyle=stroke;c.stroke();}
  }
  function rect(x,y,width,height,color){c.fillStyle=color;c.fillRect(x,y,width,height);}
  function local(x,y,k,fn){c.save();c.translate(x,y);c.scale(k,k);fn();c.restore();}
  const wall=c.createLinearGradient(0,0,0,floor);wall.addColorStop(0,colors.deep);wall.addColorStop(1,colors.wall);rect(0,0,w,h,wall);
  // Half-round illuminated café windows, etched sheet music and cutout skyline.
  const archW=w/6;
  for(let i=0;i<7;i++){
    const cx=(i+.18)*archW,rx=archW*.38,cy=h*.40,base=h*.68,ry=h*.20;
    c.beginPath();c.moveTo(cx-rx,base);c.lineTo(cx-rx,cy);c.ellipse(cx,cy,rx,ry,0,Math.PI,2*Math.PI);c.lineTo(cx+rx,base);c.closePath();
    c.fillStyle=i%2?"#36696a":"#3e7473";c.fill();c.strokeStyle="#66847a";c.lineWidth=1.3;c.stroke();c.save();c.clip();
    for(let k=0;k<7;k++){const tw=rx*.37,th=ry*(.2+((i*5+k*3)%7)*.13);rect(cx-rx+k*tw,base-th,tw-1,th,"#31595d");}
    line([[cx,cy-ry],[cx,base]],"#436766",2);line([[cx-rx,cy+ry*.25],[cx+rx,cy+ry*.25]],"#527976",1);c.restore();
  }
  // Stage-light cones stay behind scenery and performers.
  for(const q of [.17,.82]){
    const x=w*q;shape([[x-2,0],[x+w*.14,floor],[x-w*.14,floor],[x+2,0]],"#f7dfa014");
    oval(x,floor,w*.14,h*.022,"#f7dfa014");
  }
  const foot=c.createLinearGradient(0,floor,0,h);foot.addColorStop(0,"#b47b58");foot.addColorStop(.58,"#936650");foot.addColorStop(.62,"#493f36");foot.addColorStop(1,"#574232");
  rect(0,floor,w,h-floor,foot);for(let i=-2;i<14;i++)line([[w/12*i,floor],[w/12*i+(i-5)*4,h*.92]],"#79543f",1);
  line([[0,h*.91],[w,h*.91]],"#e1b974",2);
  for(let i=0;i<Math.floor(w/24);i++)oval(i*24+10,h*.97,1.5,1.5,"#ebc882");
  // Orchestra is visibly in the rear, aligned with its service station.
  function musician(who,x,i){
    const k=Math.min(unit*.78,w/n/75),y=floor-6*unit;
    local(x,y,k,()=>{
      const ink="#224245",coat=who==="drum"?"#b97c62":who==="brass"?"#ccaa69":"#77a79b";
      const skin="#ebc796";
      line([[-9,-16],[-12,0]],ink,4);line([[5,-16],[9,0]],ink,4);rect(-15,-20,28,3,"#ad8662");
      shape([[-11,-46],[1,-48],[11,-40],[9,-16],[-13,-17]],coat,ink,1.6);
      oval(-3,-56,9,10,skin,ink,1);shape([[-13,-57],[-12,-65],[-6,-69],[4,-67],[8,-59],[-1,-61]],ink);
      oval(2,-55,.9,1.2,ink);line([[0,-49],[4,-50]],ink,1);
      if(who==="brass"){
        line([[4,-53],[19,-53],[27,-55]],"#f5cf78",3);
        shape([[23,-55],[34,-61],[34,-47],[23,-51]],"#edbd69",ink,.8);
        line([[3,-38],[11,-48],[17,-49]],skin,4);line([[10,-48],[17,-48],[17,-45],[11,-45]],"#e4b96c",1.8);
      }else if(who==="drum"){
        line([[-5,-39],[2,-31],[11,-35]],skin,4);line([[4,-31],[20,-41]],"#e8c286",2);
        rect(2,-25,25,13,"#a95b4b");oval(14,-25,13,3,"#e6d9af",ink,1);line([[5,-13],[4,-2]],ink,2);line([[23,-13],[25,-2]],ink,2);
      }else{
        oval(18,-24,11,18,"#a6684c",ink,1.4);oval(18,-39,8,8,"#a6684c",ink,1.2);
        line([[19,-18],[17,-69]],"#523e34",4);oval(17,-70,3,4,"#e0b083");
        line([[16,-54],[16,-17]],"#dfbd86",1);line([[1,-39],[10,-34],[18,-36]],skin,4);line([[18,-6],[19,0]],ink,2);
      }
    });
  }
  const act=Supper.acts[s.act];
  for(let j=0;j<act.orders.length;j++){
    const [,who,pos]=act.orders[j];
    musician(who,xAt(pos)+Math.min(w/n*.20,34*unit),j);
  }
  function plate(id,x,y,k,tilt){
    local(x,y,k,()=>{
      c.rotate(tilt);
      const edge=Supper.motifs[id][2];
      shape([[-25,0],[-16,6],[13,6],[26,0]],edge,colors.ink,1);
      oval(0,0,26,5,edge,colors.ink,1);
      oval(0,-.6,19,2.7,"#f6e6bd","#927458",.8);
      for(let j=-2;j<=2;j++){const px=j*7+Math.sin(Math.PI*2*phase+s.beat)*2.4;line([[px-1,2.7],[px,4],[px+1,2.8]],"#865648",.9);}
      if(tilt){line([[28,-4],[34,-5]],"#f7cf81",1.5);line([[-31,7],[-36,10]],"#f7cf81",1.3);}
    });
  }
  for(let i=0;i<n;i++){
    const p=s.plates[i],x=xAt(i),k=Math.min(unit,w/n/68);
    const y=floor-91*unit+(i%2)*7*unit;
    line([[x,floor+3*unit],[x,y+2*unit]],"#263f3e",3.5*unit);
    line([[x+1*unit,floor+1*unit],[x+1*unit,y+4*unit]],"#e5c586",1.4*unit);
    oval(x,floor+3*unit,8*k,2.7*k,"#543e31");
    if(p.where==="rod")plate(p.id,x,y,k,p.lean?(s.beat%2?1:-1)*(.08+.09*p.lean)*(1-.6*Math.sin(phase*Math.PI)):Math.sin((s.beat+phase)*2)*.045);
    if(p.where==="broken")for(let j=0;j<4;j++)shape([[x+(j-2)*6*k,floor],[x+(j-2)*7*k+5*k,floor-3*k],[x+(j-2)*6*k+7*k,floor+2*k]],Supper.motifs[p.id][2]);
  }
  // Waiter stands on the apron. Bent knees and tray change with hands and movement.
  const px=xAt(s.pos)-Math.min(17*unit,w/n*.19),k=Math.min(unit*1.03,w/n/64);
  local(px,floor+15*unit,k,()=>{
    const ink="#263a38",skin="#e6aa82",uniform="#f5e6c2",last=s.log[s.log.length-1];
    oval(1,0,17,3,"#533e3480");
    const stride=last==="L"||last==="R"?6:1;
    line([[-4,-25],[-7,-11],[-9-stride,-2]],ink,5);line([[4,-25],[7,-12],[10+stride,-2]],ink,5);
    line([[-10-stride,-1],[-4-stride,-1]],"#111f24",3);line([[8+stride,-1],[16+stride,-1]],"#111f24",3);
    shape([[-7,-54],[2,-56],[10,-48],[8,-25],[-7,-23],[-11,-42]],uniform,ink,1.4);
    shape([[-4,-50],[3,-51],[5,-44],[9,-25],[5,-17],[-9,-21],[-7,-39]],"#c55f4d",ink,1.1);
    line([[-5,-37],[6,-39]],"#f4d5a0",1.5);
    oval(0,-63,8.5,10,skin,ink,1.1);shape([[6,-66],[11,-62],[6,-61]],skin);
    oval(3,-64,.9,1.3,ink);line([[3,-58],[6,-59]],ink,1.1);
    oval(-2,-72,10,4,"#973e35",ink,1,-.16);shape([[-10,-72],[-8,-79],[-3,-80],[6,-76],[7,-72]],"#d07759",ink,1);
    line([[-8,-47],[-14,-37],[-8,-31]],uniform,5);oval(-7,-30,2.5,2.4,skin);
    const reach=s.held||last==="F"?-52:-38;
    line([[7,-48],[13,-39],[20,reach]],uniform,5);oval(20,reach,3,2,skin);
    if(s.held)plate(s.held,22,reach-3,.66,0);
  });
  // Folded theatre valance and wings.
  const cw=Math.min(w*.035,21),vh=h*.10;
  for(const flip of [false,true]){
    c.save();if(flip){c.translate(w,0);c.scale(-1,1);}
    shape([[0,0],[cw*2.5,0],[cw*1.7,vh*2.2],[cw*.65,h*.42],[cw*1.0,floor],[0,floor]],"#a54d43");
    shape([[0,0],[cw,0],[cw*.4,h*.43],[cw*.61,floor],[0,floor]],"#6d3534");
    line([[cw*.1,h*.43],[cw*.72,h*.41]],"#ebbe77",2);c.restore();
  }
  const scallops=Math.max(6,Math.round(w/73)),sw=w/scallops;
  for(let i=0;i<scallops;i++){
    c.beginPath();c.moveTo(sw*i,0);c.lineTo(sw*(i+1),0);c.quadraticCurveTo(sw*(i+.75),vh*1.45,sw*i,vh*.18);c.closePath();c.fillStyle=i%2?"#a64c40":"#b65b49";c.fill();c.strokeStyle="#cf9c64";c.lineWidth=1;c.stroke();
  }
}