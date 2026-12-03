function drawStamp(n, label) {
  const ctx = document.getElementById('stamp').getContext('2d');
  const ink = '#284d43', paper = '#e1dfbe';
  ctx.clearRect(0,0,320,228);
  ctx.fillStyle = paper;ctx.fillRect(5,5,310,218);
  ctx.save();ctx.globalCompositeOperation='destination-out';
  for(let x=9;x<320;x+=15)for(const y of [5,223]){
    ctx.beginPath();ctx.arc(x,y,4,0,Math.PI*2);ctx.fill();
  }
  for(let y=10;y<228;y+=15)for(const x of [5,315]){
    ctx.beginPath();ctx.arc(x,y,4,0,Math.PI*2);ctx.fill();
  }
  ctx.restore();
  const stroke = (points, width=2, color=ink) => {
    ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();
    points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.stroke();
  };
  const polygon=points=>{
    ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));
    ctx.closePath();ctx.fillStyle=ink;ctx.fill();
  };
  ctx.strokeStyle=ink;ctx.lineWidth=2;ctx.strokeRect(18,18,284,192);
  ctx.fillStyle=ink;ctx.fillRect(26,27,268,139);
  ctx.save();ctx.beginPath();ctx.rect(27,28,266,137);ctx.clip();
  for(let y=32;y<165;y+=6)stroke([[26,y],[294,y-12]],.7,'#7b9381');
  if(n===0){
    ctx.fillStyle=paper;ctx.beginPath();ctx.arc(222,56,16,0,7);ctx.fill();
    for(let y=109;y<168;y+=7) for(let x=28;x<294;x+=34) {
      const h=(x+y)%7;stroke([[x,y+h],[x+10,y+h-2],[x+22,y+h]],1.5,paper);
    }
    ctx.fillStyle=paper;ctx.beginPath();ctx.moveTo(54,104);ctx.lineTo(178,104);ctx.lineTo(162,118);ctx.lineTo(74,118);ctx.fill();
    stroke([[106,102],[109,40]],3,paper);
    ctx.fillStyle=paper;ctx.beginPath();ctx.moveTo(110,43);ctx.lineTo(151,99);ctx.lineTo(111,99);ctx.fill();
    ctx.beginPath();ctx.moveTo(105,48);ctx.lineTo(68,99);ctx.lineTo(102,99);ctx.fill();
    for(let i=0;i<5;i++)stroke([[111,56+i*8],[122+i*4,95]],1,ink);
  }else if(n===1){
    ctx.fillStyle=paper;ctx.fillRect(92,40,125,130);
    polygon([[105,54],[204,54],[204,168],[105,168]]);
    ctx.strokeStyle=paper;ctx.lineWidth=3;ctx.strokeRect(124,68,62,77);
    stroke([[155,68],[155,144]],3,paper);stroke([[124,104],[185,104]],3,paper);
    ctx.fillStyle=paper;ctx.beginPath();ctx.arc(167,84,11,0,7);ctx.fill();
    for(let i=0;i<70;i++){const x=29+(i*73)%260,y=30+(i*47)%130;
      if(x<89 || x>218)stroke([[x,y],[x-4,y+6]],2,paper);}
  }else{
    for(let y=122;y<170;y+=5)stroke([[35,y],[93,y-5],[166,y+4],[240,y-7],[288,y-3]],1.5,paper);
    stroke([[165,130],[160,114],[152,95],[156,75],[163,54]],4,paper);
    ctx.fillStyle=paper;
    for(const [x,y,angle] of [[141,89,.6],[173,71,-.7]]){
      ctx.beginPath();ctx.ellipse(x,y,27,9,angle,0,7);ctx.fill();
    }
    stroke([[135,85],[151,95]],1,ink);stroke([[174,69],[159,80]],1,ink);
    for(let i=0;i<14;i++)stroke([[58+i*12,142+i%5],[65+i*12,138+i%5]],1,paper);
  }
  ctx.restore();ctx.fillStyle=ink;ctx.font='bold 23px "Noto Serif CJK SC",serif';
  ctx.fillText(label,31,196);ctx.font='16px "Noto Serif CJK SC",serif';
  ctx.textAlign='right';ctx.fillText('地方邮递',286,195);ctx.textAlign='left';
}
