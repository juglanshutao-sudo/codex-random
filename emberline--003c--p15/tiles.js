// All tokens are drawn at runtime with reproducible silhouettes and a bounded paper texture.
function paintTile(canvas, type, seed, threatened, pending) {
  const c=canvas.getContext("2d");
  canvas.width=144; canvas.height=104; c.scale(2,2);
  let randomState=(seed+71)*977;
  const random=()=>((randomState=(Math.imul(randomState,1664525)+1013904223)>>>0)/4294967296);
  const poly=(points,color)=>{
    c.fillStyle=color;c.beginPath();
    points.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.closePath();c.fill();
  };
  const line=(points,color,width=1)=>{
    c.strokeStyle=color;c.lineWidth=width;c.beginPath();
    points.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.stroke();
  };
  const pine=(x,y,h)=>{
    c.fillStyle="#65694d";c.fillRect(x-.8,y-h*.48,1.6,h*.49);
    for(const [a,b] of [[.31,.16],[.23,.36],[.16,.57]]){
      poly([[x,y-h*(b+.46)],[x+a*h,y-h*b],[x+1,y-h*(b+.05)],[x-a*h,y-h*b]],"#3b6351");
      poly([[x,y-h*(b+.46)],[x,y-h*(b+.05)],[x-a*h,y-h*b]],"#739478");
    }
  };
  const bg=type==="~"?"#a2c0b7":type==="*"?"#e5ae7d":type==="x"?"#aaac99":threatened?"#eed29b":pending || type==="="?"#f3dea0":["#d5d8ba","#d1d6b6","#d7d9bb","#cccfad"][seed%4];
  c.fillStyle=bg;c.fillRect(0,0,72,52);
  for(let j=0;j<86;j++) {
    const x=random()*72,y=random()*52;
    line([[x,y],[x+1+random()*2,y-.4]],"rgba(68,74,46,.12)",.55);
  }
  if (pending || type==="="){
    for(let j=0;j<3;j++) {
      const y=20+5*j;
      line([[22,y+7],[50,y-5]],"#775f36",3.7);
      line([[22,y+6],[50,y-6]],"#d6b785",1.3);
    }
    for(const x of [25,43])line([[x,36-(x-25)*.45],[x-2,23-(x-25)*.45]],"#5c5437",2);
  } else if(type==="~"){
    for(let j=0;j<5;j++){let x=random()*55,y=7+j*9;line([[x,y],[x+3,y-1],[x+8,y],[x+13,y-1]],"#658f89",.95);}
  } else if(type==="*"){
    poly([[20,36],[17,28],[24,32],[23,21],[29,24],[32,10],[38,18],[40,6],[48,23],[47,27],[53,22],[52,34],[45,42],[30,43]],"#b9532e");
    poly([[26,33],[31,35],[31,26],[36,30],[39,20],[44,32],[46,29],[45,38],[39,41],[31,40]],"#f7ca72");
    line([[18,44],[53,44]],"#856141",1.5);
  } else if(type==="x"){
    for(let j=0;j<4;j++){const x=10+random()*46,y=26+random()*15;line([[x-4,y+1],[x+3,y-1]],"#6c7060",1.4);line([[x,y],[x-1,y-6]],"#686958",1.7);}
  } else if("123".includes(type)){
    const ink="#334f45", roof="#9b522f",wall="#f2dcad";
    if(type==="1"){
      for(const x of [30,41])line([[x,26],[x+(x===30?-5:5),43]],ink,2.5);
      line([[29,31],[44,40]],ink,1.5);line([[42,31],[27,40]],ink,1.5);
      c.fillStyle=ink;c.fillRect(25,17,22,12);c.fillStyle=wall;c.fillRect(28,19,16,6);c.fillStyle=ink;c.fillRect(35,19,2,6);
      poly([[21,17],[35,9],[50,17]],roof);
    }else{
      c.fillStyle=ink;c.fillRect(19,26,34,15);c.fillStyle=wall;c.fillRect(21,27,29,12);
      poly(type==="2"?[[16,27],[29,14],[45,14],[56,27]]:[[16,27],[22,17],[45,16],[56,27]],roof);
      c.fillStyle=ink;c.fillRect(33,31,5,10);c.fillRect(24,29,4,4);c.fillRect(43,29,4,4);
      if(type==="3"){c.fillStyle=ink;c.fillRect(48,16,8,22);poly([[47,17],[52,11],[57,17]],roof);}
    }
  }else{
    const count=2+Math.floor(random()*3);
    for(let j=0;j<count;j++){const x=12+(j+.3+random()*.5)*46/count,y=23+random()*18;pine(x,y,12+random()*11);}
    for(let j=0;j<6;j++){const x=random()*63,y=5+random()*44;line([[x-2,y-2],[x,y],[x+2,y-3]],"#929d78",.7);}
  }
  if(threatened && !pending){c.setLineDash([4,2]);c.strokeStyle="#a9592b";c.lineWidth=1.7;c.strokeRect(2,2,68,48);c.setLineDash([]);}
  if(pending){c.strokeStyle="#283e33";c.lineWidth=2;c.strokeRect(2,2,68,48);}
}
