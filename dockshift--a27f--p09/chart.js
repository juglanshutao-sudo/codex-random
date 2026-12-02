/* All chart marks, cargo and vehicles are drawn for this game. */
(function(root) {
  const types={A:{name:'Amber freight',glyph:'▲',color:'#e8a440',ink:'#75451e'},B:{name:'Tide freight',glyph:'●',color:'#62b6a8',ink:'#185a52'},C:{name:'Signal freight',glyph:'✚',color:'#ed856b',ink:'#843b2d'}};
  function render(canvas,b,s,dir='R') {
    const w=900,h=445;
    canvas.width=w;canvas.height=h;
    const c=canvas.getContext('2d');
    const rect=(x,y,w,h,color)=>{c.fillStyle=color;c.fillRect(x,y,w,h)};
    function line(x,y,tx,ty,color,size=1){c.beginPath();c.moveTo(x,y);c.lineTo(tx,ty);c.strokeStyle=color;c.lineWidth=size;c.stroke();}
    function poly(points,color,stroke,sw=1) {
      c.beginPath();points.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.closePath();
      if(color){c.fillStyle=color;c.fill();}if(stroke){c.lineWidth=sw;c.strokeStyle=stroke;c.stroke();}
    }
    function dot(x,y,r,color,outline,sw=1){c.beginPath();c.arc(x,y,r,0,Math.PI*2);if(color){c.fillStyle=color;c.fill();}if(outline){c.strokeStyle=outline;c.lineWidth=sw;c.stroke()}}
    function glyph(type,x,y,r,col,outline=false) {
      if(type==='B'){dot(x,y,r*.82,outline?null:col,outline?col:null,3);return}
      if(type==='A'){poly([[x,y-r],[x+r*.95,y+r*.7],[x-r*.95,y+r*.7]],outline?null:col,outline?col:null,3);return}
      const v=r*.38;
      const pts=[[-v,-r],[v,-r],[v,-v],[r,-v],[r,v],[v,v],[v,r],[-v,r],[-v,v],[-r,v],[-r,-v],[-v,-v]];
      poly(pts.map(([a,b])=>[x+a,y+b]),outline?null:col,outline?col:null,3);
    }
    rect(0,0,w,h,'#285d5b');
    for(let y=16;y<h;y+=27)for(let x=12;x<w;x+=43){
      const off=((x*29+y*71)%19);
      line(x+off,y,x+4+off,y,'#39706c',1.3);
      if((x+y)%5===0){line(x+8+off,y+3,x+19+off,y+3,'#38706b',1.3);}
    }
    // Sounding contour bands and compass stay outside the working deck.
    c.lineWidth=1.3;c.strokeStyle='#3c7470';
    for(let i=0;i<8;i++){
      c.beginPath();c.moveTo(-20,180-i*9);c.bezierCurveTo(50+i*4,160-i*6,16+i*5,80-i*4,110+i*3,72-i*7);c.bezierCurveTo(178+i*4,64-i*4,153+i*4,10,196+i*3,-20);c.stroke();
      c.beginPath();c.moveTo(715+i*9,h+5);c.bezierCurveTo(730+i*9,380,790+i*7,405,807+i*7,353);c.bezierCurveTo(829+i*7,295,875+i*8,308,930,266+i*9);c.stroke();
    }
    function buoy(x,y) {
      c.save();c.translate(x,y);
      c.strokeStyle='#63908a';c.lineWidth=1;
      for(const n of [9,15]){c.beginPath();c.ellipse(0,3,n,4+n*.17,0,0,Math.PI*2);c.stroke()}
      rect(-4,-5,8,11,'#193c39');rect(-3,-7,6,9,'#dc8462');rect(-3,-3,6,3,'#f2dcb2');rect(-1,-12,2,6,'#d9c698');c.restore();
    }
    buoy(67,310);buoy(798,86);
    const traversable=b.floor.map((v,i)=>v?i:-1).filter(i=>i>=0);
    const xs=traversable.map(i=>i%b.width),ys=traversable.map(i=>Math.floor(i/b.width));
    const l=Math.min(...xs),r=Math.max(...xs),top=Math.min(...ys),bottom=Math.max(...ys);
    const tile=Math.min(77,Math.floor(655/(r-l+1)),Math.floor(353/(bottom-top+1)));
    const ox=Math.round((w-(r-l+1)*tile)/2)-l*tile;
    const oy=Math.round((h-(bottom-top+1)*tile)/2)-top*tile-5;
    const pos=i=>[ox+(i%b.width)*tile,oy+Math.floor(i/b.width)*tile];
    for(const p of traversable){const [x,y]=pos(p);rect(x+5,y+11,tile+1,tile+2,'#16433e');rect(x,y+6,tile,tile+3,'#a58d6c');}
    for(const p of traversable) {
      const [x,y]=pos(p),t=tile;
      rect(x,y,t,t,['#ddd5bb','#d4cbb0','#d8d0b6','#d5cdb2'][(p*7)%4]); 
      line(x+.5,y,x+.5,y+t,'#b8b197');line(x,y+.5,x+t,y+.5,'#b8b197');
      const edges=[[0,0,t,0,-b.width],[0,t,t,t,b.width],[0,0,0,t,-1],[t,0,t,t,1]];
      for(const [x1,y1,x2,y2,d] of edges)if(!b.floor[p+d]){
        line(x+x1,y+y1,x+x2,y+y2,'#f0dec1',5);
        if (d===b.width){line(x+6,y+t+3,x+t-6,y+t+3,'#716d58',3);rect(x+t*.36,y+t+1,t*.26,7,'#444c42');}
        if (d===-b.width){rect(x+t*.40,y-2,t*.20,4,'#736f5d');}
      }
      for(const delta of [[5,5],[t-5,t-5]])dot(x+delta[0],y+delta[1],1.2,'#a29f87');
      if (b.gateBit[p]) {
        const sealed=s.closed & b.gateBit[p];
        rect(x+4,y+4,t-8,t-8,sealed?'#45483d':'#b2aa8d');
        c.save();c.beginPath();c.rect(x+5,y+5,t-10,t-10);c.clip();
        for(let n=-t;n<2*t;n+=13)line(x+n,y+t,x+n+t,y,sealed?'#5c6050':'#d6cfab',6);
        c.restore();
        rect(x+5,y+3,t-10,5,'#333f36');rect(x+5,y+t-8,t-10,5,'#333f36');
        if(sealed){line(x+t*.32,y+t*.32,x+t*.68,y+t*.68,'#f5d39b',4);line(x+t*.68,y+t*.32,x+t*.32,y+t*.68,'#f5d39b',4);}
      }
    }
    for(const [i,p] of b.goals.entries()){
      const [x,y]=pos(p), t=tile,color=types[b.letters[i]].ink;
      c.setLineDash([6,4]);c.strokeStyle=color;c.lineWidth=2.7;c.strokeRect(x+9,y+9,t-18,t-18);c.setLineDash([]);
      glyph(b.letters[i],x+t/2,y+t/2,t*.16,color,true);
    }
    for (const [i,p] of s.boxes.entries()) {
      const [x,y]=pos(p),t=tile,v=types[b.letters[i]];
      const cx=x+t*.11,cy=y+t*.10,side=t*.78;
      rect(cx+2,cy+5,side+2,side,'#70674f');rect(cx,cy,side,side,v.ink);rect(cx+2,cy+2,side-4,side-7,v.color);
      for(let k=1;k<=6;k++)line(cx+side*k/7,cy+4,cx+side*k/7,cy+side-9,v.ink,.8);
      rect(cx+3,cy+3,side-6,3,'#f5dab3');rect(cx+3,cy+side-7,side-6,3,v.ink);
      const rr=t*.195;dot(x+t/2,y+t*.47,rr,'#f5e5c4');glyph(b.letters[i],x+t/2,y+t*.47,rr*.72,v.ink);
      if(p===b.goals[i]){dot(cx+side-4,cy+5,6,'#294e40');line(cx+side-7,cy+5,cx+side-5,cy+7,'#fff0c5',1.5);line(cx+side-5,cy+7,cx+side,cy+2,'#fff0c5',1.5);}
    }
    const [px,py]=pos(s.player);c.save();c.translate(px+tile/2,py+tile/2);c.scale(tile/68,tile/68);
    c.rotate(({R:0,D:1,L:2,U:3}[dir]||0)*Math.PI/2);
    // Overhead forklift: four wheels, rounded engine hood, cab mesh, mast and tines.
    rect(-17,-19,10,7,'#253831');rect(6,-20,9,7,'#253831');rect(-17,12,10,7,'#253831');rect(6,12,9,8,'#253831');
    poly([[-24,-10],[-20,-15],[13,-15],[16,-10],[16,10],[11,15],[-20,15],[-24,10]],'#ed8a46','#513f30',2.4);
    rect(-20,-10,8,20,'#e7a267');rect(-17,-8,2,16,'#96643e');
    rect(-9,-13,19,26,'#31443b');rect(-6,-9,12,18,'#aac0a3');
    rect(-5,-11,3,22,'#e8c793');rect(4,-11,3,22,'#e8c793');
    rect(13,-17,5,34,'#253831');rect(17,-13,12,3,'#3d443a');rect(17,10,12,3,'#3d443a');
    c.restore();
  }
  root.DockChart={render,types};
})(globalThis);
