/* Original cut-paper night panorama. All geometry uses a 900 × 270 artboard. */
function drawScene(station) {
  const canvas=document.getElementById("scene"), ctx=canvas.getContext("2d");
  const w=canvas.clientWidth,h=canvas.clientHeight,d=Math.min(devicePixelRatio||1,2);
  canvas.width=Math.round(w*d);canvas.height=Math.round(h*d);
  const scale=Math.max(w/900,h/270);
  // On a portrait screen, keep the bus and moon inside the illustration.
  const moonX=735-station*34, bx=510+station*24;
  const centerOffset=(w-900*scale)/2;
  const rightEdge=Math.max(moonX+34,bx+199);
  const offsetX=Math.min(centerOffset,w-rightEdge*scale);
  ctx.setTransform(scale*d,0,0,scale*d,offsetX*d,(h-270*scale)*d/2);
  const rect=(x,y,a,b,color)=>{ctx.fillStyle=color;ctx.fillRect(x,y,a,b);};
  const line=(x,y,u,v,color,width=1)=>{ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.stroke();};
  const circle=(x,y,r,color)=>{ctx.fillStyle=color;ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.fill();};
  const polygon=(points,color)=>{ctx.fillStyle=color;ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();ctx.fill();};
  const sky=ctx.createLinearGradient(0,0,0,235);
  sky.addColorStop(0,["#1a3243","#172f46","#233b49"][station]);sky.addColorStop(1,"#78928a");rect(0,0,900,270,sky);
  circle(moonX,53,26,"#d4bf8d");circle(moonX,53,21,"#e9d3a0");
  for(let i=0;i<60;i++){
    const x=(i*167+49)%900, y=(i*97+45)%103;
    rect(x,y,(i%4===0)?2:1,1,"rgba(240,225,180,.48)");
  }
  for(let i=0;i<77;i++){
    const x=i*13-25, ht=12+(i*43)%49;
    rect(x,163-ht,10+i%9,ht,"#45616a");
    if(i%5===0)line(x+5,163-ht,x+5,153-ht,"#45616a",1);
    for(let j=0;j<ht/9;j++) if((i+j)%3===1)rect(x+3,166-ht+j*8,2,2,"#b6ad87");
  }
  rect(0,164,900,106,"#345761");
  for(let i=0;i<230;i++){let x=(i*197)%900,y=167+(i*37)%105;rect(x,y,4+(i*13)%29,1,i%8===0?"#ada88a":"#62827e");}
  /* Through truss silhouettes and masonry piers of the river crossing. */
  for(let i=0;i<8;i++){
    const x=i*140-28;
    rect(x+58,155,10,50,"#2e464a");polygon([[x+54,204],[x+71,204],[x+76,212],[x+49,212]],"#293f43");
    line(x,155,x+36,125,"#293f46",3);line(x+36,125,x+103,125,"#293f46",3);
    line(x+103,125,x+140,155,"#293f46",3);
    for(let j=0;j<4;j++)line(x+35+j*17,125+(j%2)*29,x+52+j*17,154-(j%2)*29,"#293f46",2);
  }
  rect(0,155,900,6,"#2d454a");
  /* Slant rain in screen-printed ink. */
  if(station<2)for(let i=0;i<100;i++){let x=(i*73)%905,y=(i*97)%260;line(x,y,x-4,y+8,"rgba(209,224,202,.16)");}
  polygon([[0,255],[900,204],[900,270],[0,270]],"#192e34");
  line(0,252,900,200,"#849183",3);
  const by=163;
  ctx.save();ctx.translate(bx,by);
  polygon([[0,15],[8,6],[161,3],[181,13],[189,41],[189,55],[3,63]],"#162c32");
  polygon([[2,15],[8,8],[159,6],[177,15],[183,34],[2,43]],"#decaa2");
  polygon([[4,43],[182,35],[186,45],[2,54]],"#b95f49");
  polygon([[3,54],[186,45],[187,51],[4,60]],"#bdad8e");
  for(let i=0;i<9;i++){
    let x=10+i*16.3,y=14-i*.48;polygon([[x,y],[x+13,y-.4],[x+13,y+18],[x,y+19]],i%3===1?"#e3b87b":"#698182");
    if(i%3!==2){circle(x+8,y+9,2.9,"#334749");polygon([[x+4,y+14],[x+8,y+11],[x+12,y+14],[x+13,y+18],[x+3,y+18]],"#334749");}
  }
  polygon([[159,12],[174,17],[179,30],[160,31]],"#708b87");
  for(const x of [29,152]){circle(x,59-x*.05,8,"#14252a");circle(x,59-x*.05,3.6,"#818079");}
  rect(181,38,5,3,"#fae6a7");rect(2,46,4,3,"#f37b56");
  polygon([[187,37],[260,34],[280,42],[188,41]],"rgba(238,216,152,.17)");ctx.restore();
  for(const x of [445,825]){line(x,211,x,92,"#233a3e",3);line(x,93,x+15,86,"#233a3e",3);rect(x+13,85,13,3,"#ead4a2");}
}
