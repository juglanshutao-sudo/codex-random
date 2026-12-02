// Original seeded print illustration. The working boat shifts bank and sits lower under load.
const paintRiver = (() => {
  function rng(seed) {
    let x=seed;
    return () => ((x=Math.imul(x,1664525)+1013904223>>>0)/4294967296);
  }
  const palettes=[
    ["#e4cb94","#d38954","#b0b294","#929d80","#637f70","#a6b3a0","#607f70","#273f37","#e0d3ae"],
    ["#e6d7a5","#dca557","#b5b99a","#94a485","#678675","#a4bbaf","#698d82","#29473c","#dedcbe"],
    ["#ddba99","#bb6748","#ac9d8a","#8e9082","#617b70","#98a9a1","#637e77","#273f39","#ddcbb4"]
  ];
  return function draw(canvas,day,s,load,count) {
    const c=canvas.getContext("2d");
    const width=1000,height=370;
    canvas.width=width*1.5;canvas.height=height*1.5;
    c.scale(1.5,1.5);
    const [sky,sun,far,middle,near,water,ripple,ink,paper]=palettes[day];
    const rand=rng(31041+day*124);
    function polygon(points,color) {
      c.fillStyle=color;c.beginPath();c.moveTo(...points[0]);
      for(const p of points.slice(1)) c.lineTo(...p);
      c.closePath();c.fill();
    }
    function line(x1,y1,x2,y2,color,w=1) {
      c.strokeStyle=color;c.lineWidth=w;c.beginPath();c.moveTo(x1,y1);c.lineTo(x2,y2);c.stroke();
    }
    function oval(x,y,rx,ry,color,angle=0){
      c.fillStyle=color;c.beginPath();c.ellipse(x,y,rx,ry,angle,0,Math.PI*2);c.fill();
    }
    c.fillStyle=sky;c.fillRect(0,0,width,height);
    const sunX=day===1?700:745,sunY=day===2?136:85;
    oval(sunX,sunY,37,37,sun);
    for(let i=0;i<70;i++){
      const y=rand()*159,x=rand()*1000;
      line(x,y,x+rand()*70+10,y,paper,rand()*2+.4);
    }
    function ridge(y,amp,scale,base,seed){
      const pts=[];
      for(let x=-10;x<1012;x+=7) pts.push([x,y+amp*(.5*Math.sin(x/scale+seed)+.3*Math.sin(x/(scale*.49)+seed*2))+(rand()-.5)*2]);
      polygon([...pts,[1010,197],[-10,197]],base);
    }
    ridge(143,33,94,far,1.6);ridge(156,24,83,middle,2.7);
    // Low distant hamlet, some luminous doorways and willow strokes.
    for(let i=0;i<27;i++){
      const x=446+rand()*390,y=162+rand()*7, w=5+rand()*8;
      c.fillStyle=near;c.fillRect(x,y-6,w,6);
      polygon([[x-2,y-6],[x+w*.45,y-10],[x+w+2,y-6]],near);
      c.fillStyle=paper;c.fillRect(x+w*.5,y-3,1.4,3);
    }
    for(let i=0;i<260;i++){
      let x=rand()*1000;
      if(x>340&&x<660 &&rand()>.12) continue;
      let y=171+2*Math.sin(x*.05), h=1+rand()*8;
      polygon([[x-3,y],[x-1,y-h],[x+1,y-h*.73],[x+3,y]],near);
    }
    c.fillStyle=water;c.fillRect(0,171,width,200);
    for(let i=0;i<660;i++){
      const y=171+rand()*200,x=rand()*1000;
      const len=(y-157)*(.025+rand()*.21);
      c.globalAlpha=.25+rand()*.53; line(x,y,x+len,y+(rand()-.5)*.9,rand()>.45?ripple:paper,.5+(y-170)*.005);
    }
    c.globalAlpha=1;
    polygon([[0,160],[81,165],[197,173],[251,178],[312,181],[238,185],[310,191],[104,198],[0,208]],near);
    polygon([[1000,158],[909,166],[855,173],[803,182],[893,181],[824,190],[776,194],[922,200],[1000,217]],near);
    const dock=(x,flip)=>{
      c.save();c.translate(x,0);c.scale(flip,1);
      for(const [px,py] of [[48,246],[157,240],[236,232]]){
        polygon([[px,py-5],[px+5,py-5],[px+4,py+18],[px+1,py+20]],ink);
        line(px,py+21,px+10,py+21,ripple,2);
      }
      polygon([[-8,247],[232,226],[258,228],[251,233],[0,260]],ink);
      for(let i=5;i<239;i+=10) line(i,247-i*.086,i+9,250-i*.086,paper,1);
      c.restore();
    };
    dock(0,1);dock(1000,-1);
    const bx=s.bank===0?271:727, by=250+load*1.45;
    c.save();c.translate(bx,by);c.scale(s.bank===0?1:-1,1);
    for(let i=0;i<9;i++) line(-61+i*11,11+rand()*3,-46+i*12,11+rand()*3,ripple,1.6);
    polygon([[-86,-6],[-68,0],[-32,4],[26,4],[66,-2],[86,-12],[76,1],[61,8],[26,13],[-33,13],[-67,7]],ink);
    line(-60,3,56,4,paper,1.5);line(61,1,76,-4,paper,1);
    // Hooped rain awning.
    c.fillStyle=ink;c.beginPath();c.moveTo(-43,-2);c.quadraticCurveTo(-43,-36,-22,-38);c.lineTo(4,-37);c.quadraticCurveTo(24,-34,26,1);c.closePath();c.fill();
    for(let i=0;i<6;i++){
      c.strokeStyle=paper;c.lineWidth=1.2;c.beginPath();c.moveTo(-37+i*7,0);c.quadraticCurveTo(-39+i*7,-24,-23+i*6,-35);c.stroke();
    }
    polygon([[45,-4],[47,-20],[43,-31],[48,-34],[55,-22],[53,-7],[58,0],[52,0],[48,-10],[48,0]],ink);
    oval(46,-35,4,4,ink);polygon([[36,-36],[44,-42],[54,-36]],ink);line(48,-26,38,-18,ink,3);line(31,-40,65,16,ink,2.2);
    for(let i=0;i<count;i++){
      const q=-53+i*79;
      oval(q,-12,3.8,3.8,ink);polygon([[q-4,-7],[q+2,-9],[q+5,0],[q-6,0]],ink);
    }
    c.restore();
    // Botanical foreground from separate strokes and lanceolate leaves.
    function reed(x,base,h,lean,col,head) {
      const cx=x+lean*.32,cy=base-h*.64,tx=x+lean,ty=base-h;
      c.strokeStyle=col;c.lineWidth=Math.max(.8,h*.012);c.beginPath();c.moveTo(x,base);c.quadraticCurveTo(cx,cy,tx,ty);c.stroke();
      for(let k=0;k<3;k++){
        const f=.22+k*.2,px=x+lean*f*.85,py=base-h*f,dir=k%2===0?-1:1;
        const dx=dir*h*(.12+rand()*.22),dy=-h*(.10+rand()*.18);
        c.fillStyle=col;c.beginPath();c.moveTo(px,py);c.quadraticCurveTo(px+dx*.49,py+dy*.93,px+dx,py+dy);c.quadraticCurveTo(px+dx*.44,py+dy*.35,px,py);c.fill();
      }
      if(head){const a=Math.atan2(-h*.36,lean*.68);oval(tx,ty,Math.max(3,h*.09),Math.max(1.7,h*.016),col,a);}
    }
    for(const [edge,dir] of [[0,1],[1000,-1]]){
      for(let l=0;l<2;l++){
        for(let i=0;i<58;i++){
          const pos=Math.pow(rand(),1.55),x=edge+dir*pos*(l?205:256),base=380-rand()*11;
          reed(x,base,24+(1-pos)*rand()*(l?220:185),dir*(rand()*62-13),l?ink:near,i%3===0);
        }
      }
    }
    for(let i=0;i<21;i++){
      const x=rand()*1000,y=rand()*370;
      line(x,y,x+rand()*2+.3,y,paper,.8);
    }
    // Narrow V wings belong to the distant shore, their position follows the chapter.
    for(let i=0;i<5;i++){
      const x=510+i*15+rand()*9,y=67+Math.sin(i)*7+day*4;
      line(x-4,y-1,x,y+1,near,1.2);line(x,y+1,x+4,y-2,near,1.2);
    }
  };
})();
