/* Original marks and press diagram, drawn in a 600 × 348 plate space. */
const Engraving = (() => {
  const ink = "#27352e", paper = "#f7efd9", metal = "#c8d3bb", light = "#e3e7ce", red = "#96381f";
  function canvasContext(canvas, width, height) {
    const pixels = Math.min(window.devicePixelRatio || 1, 2);
    const box = canvas.getBoundingClientRect();
    canvas.width = Math.max(1, Math.round(box.width * pixels));
    canvas.height = Math.max(1, Math.round(box.height * pixels));
    const c = canvas.getContext("2d");
    c.scale(canvas.width / width, canvas.height / height);
    return c;
  }
  function path(c, shape, color, fill = true, width = 1) {
    const p = new Path2D(shape);
    if (fill) {c.fillStyle = color; c.fill(p);}
    else {c.strokeStyle = color; c.lineWidth = width; c.stroke(p);}
  }
  function circle(c, x, y, radius, color, fill = true, width = 1) {
    c.beginPath(); c.arc(x, y, radius, 0, Math.PI * 2);
    if (fill) {c.fillStyle = color; c.fill();}
    else {c.strokeStyle = color; c.lineWidth = width; c.stroke();}
  }
  function ray(c, x, y, angle, r1, r2, color, width) {
    c.beginPath();c.moveTo(x + r1 * Math.cos(angle), y + r1 * Math.sin(angle));
    c.lineTo(x + r2 * Math.cos(angle), y + r2 * Math.sin(angle));
    c.strokeStyle = color;c.lineWidth = width;c.stroke();
  }
  function mark(c, id, x, y, size, color = ink, cut = paper) {
    c.save();c.translate(x, y);c.scale(size / 64, size / 64);c.lineJoin = "round";c.lineCap = "round";
    if (id === "A") {
      c.rotate(.34);
      path(c, "M-18 -3 Q-21 15 -5 23 L0 29 L3 24 Q19 19 19 -3Z", color);
      path(c, "M-21 -5 Q-23 -15 -10 -19 Q3 -24 16 -17 Q22 -13 22 -5 Q2 3 -21 -5Z", color);
      path(c, "M-1 -19 Q-3 -28 6 -31 L9 -28 Q2 -25 4 -20Z", color);
      for (let n = -14; n <= 12; n += 7) path(c, 'M' + n + ' -10 l3 2 2 -3', cut, false, 1.5);
      for (let n = -10; n <= 13; n += 7) path(c, 'M' + n + ' -15 l2 2 2 -2', cut, false, 1.3);
      path(c, "M-12 2 Q-15 11 -7 18 M-8 3 Q-10 8 -7 13", cut, false, 1.7);
    } else if (id === "M") {
      for (const sign of [-1, 1]) {
        c.save();c.scale(sign,1);
        path(c,"M1 -4 Q10 -19 29 -25 Q27 -8 20 4 Q16 8 7 8 Q22 3 22 10 Q23 23 10 24 L2 9Z",color);
        path(c,"M6 1 Q16 -10 24 -15 M8 5 Q16 0 22 -7 M7 12 L14 18",cut,false,1.3);
        circle(c,19,-9,3.2,cut);circle(c,19,-9,1.4,color);circle(c,15,13,2,cut);
        path(c,"M0 -6 Q4 -20 10 -21",color,false,1.6);c.restore();
      }
      path(c,"M0 -9 Q6 -5 2 15 L0 23 L-3 14 Q-6 -4 0 -9Z",color);circle(c,0,-8,3.6,color);
    } else if (id === "E") {
      for (let i = 0; i < 13; i++) {const a = Math.PI * i / 12;ray(c,0,0,a,19,25,color,1.4);ray(c,0,0,-a,19,25,color,1.4);}
      path(c,"M-30 0 Q-2 -29 30 0 Q0 29 -30 0Z",color);
      path(c,"M-24 0 Q0 -17 24 0 Q0 18 -24 0Z",cut);circle(c,0,0,10,color);circle(c,0,0,5,cut,false,1.1);circle(c,-2,-3,2.1,cut);
    } else if (id === "S") {
      for (let i=0;i<8;i++) {c.save();c.rotate(i*Math.PI/4);const len=i%2===0?30:23;path(c,'M0 -'+len+' L6 -6 L0 0 L-6 -6Z',color);path(c,'M0 -'+(len-3)+' L0 -3 L-3 -7Z',cut);c.restore();}
      circle(c,0,0,3,color);
    } else {
      circle(c,0,0,23,color,false,2);c.fillStyle=color;c.font="bold 39px Georgia";c.textAlign="center";c.fillText("?",0,14);
    }
    c.restore();
  }
  function label(c, str, x, y, color = ink, size = 10, align = "center") {
    c.fillStyle=color;c.font='bold '+size+'px "Courier New", monospace';c.textAlign=align;c.fillText(str,x,y);
  }
  function bolt(c, x, y, r = 5) {
    circle(c,x,y,r,ink);circle(c,x-.6,y-.8,r-1.3,light);path(c,'M'+(x-r/2)+' '+(y+r/2)+' l'+r+' -'+r,ink,false,1.2);
  }
  function wheel(canvas, state) {
    const compact=canvas.getBoundingClientRect().width<430;
    const c = canvasContext(canvas,compact?464:600,compact?332:348);
    if(compact)c.translate(-68,-12);
    c.fillStyle=metal;c.fillRect(0,0,600,348);
    c.save();c.globalAlpha=.22;c.fillStyle="#617260";
    for(let row=0;row<348;row+=7)for(let x=(row%2)*3;x<600;x+=7)c.fillRect(x,row,.85,.85);
    c.restore();
    for(const x of [16,584])for(const y of [15,333]){path(c,'M'+(x-5)+' '+y+' h10 M'+x+' '+(y-5)+' v10',"#819278",false,1);}
    const cx=300,cy=180;
    // The bed plate and two bearing housings.
    path(c,"M120 126 L153 106 L447 106 L480 126 V231 L457 249 H143 L120 231Z",ink);
    path(c,"M120 121 L153 101 L447 101 L480 121 V226 L457 244 H143 L120 226Z",light);
    path(c,"M120 121 L153 101 L447 101 L480 121 V226 L457 244 H143 L120 226Z",ink,false,2);
    for(let x=124;x<477;x+=5){if(x<148||x>449)path(c,'M'+x+' 166 l0 24',"#72826c",false,.8);}
    for(const x of [137,463])for(const y of [126,219])bolt(c,x,y,6);
    // Outer serrated rim, cut as one continuous silhouette.
    c.beginPath();
    for(let t=0;t<64*4;t++){
      const a=t*Math.PI*2/(64*4),r=t%4===1||t%4===2?142:138;
      const x=cx+Math.cos(a)*r,y=cy+Math.sin(a)*r;
      if(t===0)c.moveTo(x,y);else c.lineTo(x,y);
    }
    c.closePath();c.fillStyle=ink;c.fill();
    circle(c,cx,cy,136,"#a9b99e");circle(c,cx,cy,133,ink,false,1.2);
    for(let i=0;i<120;i++)ray(c,cx,cy,i*Math.PI/60,129,132,ink,i%5===0?1.4:.7);
    circle(c,cx,cy,126,ink);circle(c,cx,cy,123,"#80927e");circle(c,cx,cy,118,ink,false,1);
    for(let i=0;i<4;i++) {
      const a=Math.PI/4+i*Math.PI/2;
      ray(c,cx,cy,a,14,94,ink,36);ray(c,cx,cy,a,13,94,light,31);
      ray(c,cx,cy,a+.07,20,90,"#81927c",1);
    }
    const positions=[[244,124],[356,124],[356,236],[244,236]];
    positions.forEach(([x,y],i)=>{
      circle(c,x,y+2,40,ink);circle(c,x,y,39,light);circle(c,x,y,36,ink,false,1.4);
      circle(c,x,y,33,paper);circle(c,x,y,32,ink,false,.8);
      mark(c,state.ring[i],x,y,49);
    });
    circle(c,cx,cy,19,ink);circle(c,cx,cy,16,"#acbba3");circle(c,cx,cy,12,ink,false,1);bolt(c,cx,cy,7.5);
    // Read-head brackets enclose only the exposed top pair.
    path(c,"M196 101 V83 H213 M387 83 H404 V101 M196 151 V167 H213 M387 167 H404 V151",red,false,3);
    path(c,"M197 74 V68 H402 V74",red,false,1.5);
    c.fillStyle=metal;c.fillRect(242,57,116,19);label(c,"READ HEAD  →",300,71,red,12);
    for(const [x,n] of [[244,"1"],[356,"2"]]){circle(c,x,78,7.2,red);label(c,n,x,81.1,paper,9);}
    if(!compact){label(c,"DIE",76,164,ink,11);label(c,"CARRIER",76,178,ink,11);path(c,"M73 187 H110",ink,false,1);
    label(c,"TOP",523,164,ink,11);label(c,"PAIR",523,178,ink,11);path(c,"M492 186 H512 M492 186 L478 173 L409 149",red,false,1);}
    label(c,"CLOCKWISE FROM TOP LEFT",300,335,ink,9);
    canvas.setAttribute("aria-label","Clockwise from top left: "+[...state.ring].map(x=>Counterseal.names[x]).join(", ")+". The top two are under the read head.");
  }
  function icon(canvas,id){mark(canvasContext(canvas,64,64),id,32,32,58);}
  function printProof(i, moves) {
    const p=Counterseal.plates[i];
    const states=Counterseal.trace(p,moves);
    const impressions=moves.flatMap((move,j)=>typeof move==="number"?[{row:move,step:j+1,dies:states[j].ring.slice(0,2)}]:[]);
    const canvas=document.createElement("canvas");
    canvas.width=760;canvas.height=330+impressions.length*105;
    canvas.className="proof-sheet";canvas.setAttribute("role","img");
    canvas.setAttribute("aria-label",p.title+" proof. "+impressions.map(v=>"Row "+(v.row+1)+": "+[...v.dies].map(id=>Counterseal.names[id]).join(" then ")+" at step "+v.step).join(". "));
    const c=canvas.getContext("2d");
    c.fillStyle=paper;c.fillRect(0,0,canvas.width,canvas.height);
    const bottom=canvas.height-35;
    const rule=(y,color)=>{c.strokeStyle=color;c.lineWidth=1.2;c.beginPath();c.moveTo(42,y);c.lineTo(718,y);c.stroke();};
    rule(53,ink);rule(190,ink);rule(bottom-37,ink);
    for(const x of [32,728])for(const y of [32,bottom+5]){
      path(c,'M'+(x-7)+' '+y+' h14 M'+x+' '+(y-7)+' v14',red,false,1.3);
    }
    label(c,"COUNTERSEAL PRINTING WORKS",44,41,ink,13,"left");
    label(c,"COMMISSION "+String(i+1).padStart(2,"0")+" / 08",716,41,ink,13,"right");
    c.textAlign="left";c.fillStyle=ink;c.font="bold 55px Georgia,serif";c.fillText(p.title,40,132);
    c.fillStyle=red;c.font="italic 21px Georgia,serif";c.fillText("Workshop proof  /  "+p.brief,43,166);
    impressions.forEach((print,j)=>{
      const y=217+j*105;
      label(c,"ROW  "+String(print.row+1).padStart(2,"0"),43,y+28,ink,15,"left");
      label(c,"STEP "+String(print.step).padStart(2,"0"),43,y+49,ink,12,"left");
      const dark=j%2===0?ink:red;
      [...print.dies].forEach((id,k)=>{
        const x=212+k*109;
        c.save();c.translate(x,y+31);c.rotate(j%2===0?-.025:.025);
        c.strokeStyle=dark;c.lineWidth=2.8;c.strokeRect(-38,-34,76,68);
        c.lineWidth=.9;c.strokeRect(-34,-30,68,60);mark(c,id,0,0,52,dark,paper);c.restore();
      });
      label(c,[...print.dies].map(id=>Counterseal.names[id]).join(" / ").toUpperCase(),716,y+35,ink,15,"right");
      rule(y+77,"#adab94");
    });
    const par=Counterseal.routes[i].length;
    label(c,(moves.length===par?"PERFECT IMPRESSION":"ACCEPTED IMPRESSION"),44,bottom-9,red,14,"left");
    label(c,moves.length+" STEPS  /  OPTIMUM "+par,716,bottom-9,ink,13,"right");
    return canvas;
  }
  return {wheel,icon,printProof};
})();
