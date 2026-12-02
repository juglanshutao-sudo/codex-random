/* Original pixel scenery. The entire garden is painted on a 384 × 236 logical screen. */
const GardenArt = (() => {
  const W = 384, H = 236, DX = 31, DY = 22, X0 = 53, Y0 = 68;
  const palette = [
    {name:'Rose', dark:'#843b4d', mid:'#dc7682', light:'#ffc0a9'},
    {name:'Iris', dark:'#554778', mid:'#ac93e0', light:'#e0c8ff'},
    {name:'Reed', dark:'#356956', mid:'#83ba82', light:'#c7e8ab'}
  ];
  function random(seed) {
    let state = seed >>> 0;
    return () => { state = (1664525 * state + 1013904223) >>> 0; return state / 4294967296; };
  }
  function rect(c,x,y,w,h,color) { c.fillStyle=color; c.fillRect(Math.round(x),Math.round(y),w,h); }
  function pixelLine(c,x,y,ex,ey,color,width=1) {
    const steps=Math.max(Math.abs(ex-x),Math.abs(ey-y),1);
    for(let i=0;i<=steps;i++) rect(c,x+(ex-x)*i/steps,y+(ey-y)*i/steps,width,width,color);
  }
  function polygon(c,points,color) {
    // Scanline fill keeps all silhouette edges on the same pixel grid.
    const top=Math.min(...points.map(p=>p[1])), bottom=Math.max(...points.map(p=>p[1]));
    for(let y=Math.ceil(top);y<=bottom;y++) {
      const edges=[];
      for(let i=0,j=points.length-1;i<points.length;j=i++) {
        const a=points[i],b=points[j];
        if((a[1]>y)!==(b[1]>y)) edges.push(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]));
      }
      edges.sort((a,b)=>a-b);
      for(let i=0;i+1<edges.length;i+=2) rect(c,Math.ceil(edges[i]),y,Math.ceil(edges[i+1])-Math.ceil(edges[i]),1,color);
    }
  }
  function disk(c,x,y,r,color) {
    for(let dy=-r;dy<=r;dy++) {const dx=Math.floor(Math.sqrt(r*r-dy*dy));rect(c,x-dx,y+dy,2*dx+1,1,color);}
  }
  function star(c,x,y,color) {rect(c,x-2,y,5,1,color);rect(c,x,y-2,1,5,color);}
  function fir(c,x,y,h,tone,light=tone) {
    rect(c,x-1,y-h,2,h,tone);
    for(let j=1;j<=6;j++) {
      const top=y-h+Math.floor((j-1)*h*.125), bottom=top+Math.ceil(h*.30), w=Math.ceil(j*h*.028);
      polygon(c,[[x,top],[x+w,bottom-1],[x+2,bottom-2],[x-1,bottom],[x-w,bottom]],tone);
      pixelLine(c,x-1,top+3,x-w,bottom-1,light);
    }
  }
  function fern(c,x,y,size,r,shade) {
    const colors=shade?['#213d42','#2d5254','#385c54']:['#325455','#477367','#648374'];
    for(let j=0;j<5;j++) {
      const bend=(j-2)*size*.13, top=size*(.6+.4*r()), sx=x+bend, sy=y-top;
      pixelLine(c,x,y,sx,sy,colors[0]);
      for(let k=1;k<=4;k++) {
        const px=x+bend*k/5, py=y-top*k/5, width=(5-k)*size*.07;
        pixelLine(c,px,py,px-width-1,py-2,colors[(j+k)%2+1]);
        pixelLine(c,px,py,px+width,py-3,colors[(j+k+1)%2+1]);
      }
    }
  }
  function flowers(c,x,y,r,p=0,n=4) {
    for(let j=0;j<n;j++) {
      const px=x+Math.floor(r()*14)-7, py=y+Math.floor(r()*5), h=3+Math.floor(r()*6);
      pixelLine(c,px,py,px+1,py-h,'#57816c');rect(c,px-1,py-3,2,1,'#87a486');
      rect(c,px,py-h-1,3,2,palette[p].mid);rect(c,px+1,py-h-2,1,3,palette[p].light);
    }
  }
  function rock(c,x,y,v=1) {
    polygon(c,[[x-5*v,y],[x-3*v,y-4*v],[x+2*v,y-5*v],[x+5*v,y-2*v],[x+6*v,y],[x+3*v,y+2*v],[x-3*v,y+1*v]],'#394656');
    pixelLine(c,x-3*v,y-4*v,x+2*v,y-5*v,'#646577');rect(c,x+1,y-2,3,1,'#566071');
  }
  function landscape(c,stage) {
    const r=random(915+stage*71);
    const sky=['#171d32','#20263e','#292e48','#30344c','#423c54','#504254','#514957'];
    sky.forEach((s,i)=>rect(c,0,i*7,W,9,s));
    for(let i=0;i<67;i++){ const x=r()*W,y=r()*33;rect(c,x,y,r()>.88?2:1,1,r()>.7?'#ced3c0':'#7f8294');}
    const moonX=286+stage*3, moonY=18; disk(c,moonX,moonY,10,'#95968e');disk(c,moonX,moonY-1,9,'#dedabb');disk(c,moonX+5,moonY-4,8,'#292e48');
    for(let i=0;i<12;i++) {const x=r()*W,y=32+r()*12;rect(c,x,y,5+Math.floor(r()*21),1,'#685769');}
    for(let k=0;k<3;k++) {
      const pts=[[-15,61]];
      for(let x=-15;x<W+22;x+=9) pts.push([x,Math.floor(33+k*5+7*Math.sin(x*.028+k*2)+r()*5)]);
      pts.push([W+22,70],[-15,70]);polygon(c,pts,['#524d65','#38445a','#2c3b4d'][k]);
    }
    for(let x=0;x<=W;x+=4+Math.floor(r()*5)) fir(c,x,60+r()*5,8+Math.floor(r()*19),'#263746','#304351');
    rect(c,0,62,W,H-62,'#293d3e');
    for(let i=0;i<1700;i++) {
      const x=Math.floor(r()*W),y=62+Math.floor(r()*(H-62));rect(c,x,y,1+Math.floor(r()*4),1,['#2f4442','#304946','#263a39','#364c47'][i%4]);
    }
    // A stream runs behind the terrace; each bank has a stepped edge and separate ripples.
    for(let x=0;x<W;x++) {
      const y=Math.round(60+3*Math.sin(x*.032)+2*Math.sin(x*.082));rect(c,x,y,1,9,'#253e50');rect(c,x,y+8,1,2,'#344f53');
    }
    for(let i=0;i<80;i++){const x=r()*W,y=61+3*Math.sin(x*.032)+2*Math.sin(x*.082)+r()*5;rect(c,x,y,2+Math.floor(r()*7),1,i%4?'#3d5864':'#6a777d');}
    for(let i=0;i<52;i++){const x=r()*W,y=71+r()*157;fern(c,x,y,4+r()*8,r,true);}
    for(let k=0;k<2;k++) {
      for(let i=0;i<14;i++) { const x=k?W-r()*30:r()*30,y=60+r()*158;fir(c,x,y,14+r()*27,'#1b3337','#33514e'); }
    }
    for(let i=0;i<23;i++){const x=r()*W,y=205+r()*34;fern(c,x,y,10+r()*12,r,false);if(i%4===0)flowers(c,x+5,y,r,i%3,3);}
    for(const [x,y] of [[39,92],[348,124],[21,190],[335,208],[71,211],[272,197]]){rock(c,x,y);fern(c,x+7,y+1,12,r,false);}
    for(const [x,y] of [[36,132],[345,167],[84,195],[321,198],[42,212]]) flowers(c,x,y,r,(x+stage)%3,6);
  }
  function stone(c,x,y,seed) {
    const r=random(seed), colors=['#7e8e7d','#829482','#839582','#788c7a','#85947f'];
    rect(c,x-1,y+4,32,20,'#233438');rect(c,x+1,y+2,29,21,'#394c48');rect(c,x+1,y+20,28,2,'#556b5c');
    rect(c,x+2,y+1,26,18,colors[seed%colors.length]);rect(c,x,y+4,30,12,colors[seed%colors.length]);rect(c,x+1,y+3,29,14,colors[seed%colors.length]);
    rect(c,x+3,y+1,23,1,'#adb39a');rect(c,x+1,y+4,1,10,'#96a38b');rect(c,x+3,y+18,24,1,'#647c68');
    for(let i=0;i<11;i++) {const px=x+3+r()*22,py=y+4+r()*11;rect(c,px,py,i%4===0?2:1,1,i%2?'#93a28a':'#748974');}
    if(seed%4===0){pixelLine(c,x+18,y+2,x+16,y+5,'#687d6c');rect(c,x+14,y+5,3,1,'#687d6c');}
  }
  function glyph(c,x,y,f,ink) {
    if(f===0){rect(c,x,y-3,1,7,ink);rect(c,x-3,y,7,1,ink);rect(c,x-1,y-1,3,3,ink);}
    if(f===1){pixelLine(c,x-2,y-2,x+2,y+2,ink);pixelLine(c,x+2,y-2,x-2,y+2,ink);rect(c,x,y-4,1,3,ink);}
    if(f===2){rect(c,x-3,y-1,1,4,ink);rect(c,x,y-4,1,7,ink);rect(c,x+3,y-2,1,5,ink);}
  }
  function plate(c,x,y,f,active=false,occupied=false) {
    const p=palette[f];rect(c,x-7,y+2,15,5,'#485848');rect(c,x-8,y-4,17,7,p.dark);rect(c,x-5,y-7,11,12,p.dark);
    rect(c,x-6,y-4,13,7,p.mid);rect(c,x-4,y-6,9,10,p.mid);rect(c,x-4,y-6,9,1,p.light);
    if(occupied){
      // Exposed platform edges and a front mark stay visible beneath the keeper.
      rect(c,x-13,y+3,27,6,p.dark);rect(c,x-12,y+2,25,4,p.mid);
      rect(c,x-13,y,4,4,p.light);rect(c,x+10,y,4,4,p.light);
      rect(c,x-4,y+4,9,6,p.dark);glyph(c,x,y+7,f,p.light);
    }else glyph(c,x,y-1,f,p.dark);if(active) {rect(c,x-9,y-5,1,3,p.light);rect(c,x+9,y-5,1,3,p.light);}
  }
  function gate(c,x,y,f,open) {
    const p=palette[f];
    rect(c,x-11,y+4,23,3,'#41534a');
    for(const side of [-1,1]) {
      const px=x+side*10;rect(c,px-2,y-5,5,12,'#3f4142');rect(c,px-1,y-5,3,11,p.dark);rect(c,px-1,y-7,3,3,p.light);rect(c,px,y-10,1,3,p.mid);
    }
    if(open){
      rect(c,x-6,y-4,13,9,'#acb095');rect(c,x-5,y-5,11,1,'#c5c5a6');
      for(const side of [-1,1]){
        const edge=x+side*10;rect(c,edge-2,y-5,5,10,p.mid);rect(c,edge-2,y-6,5,2,p.light);
        pixelLine(c,edge,y+2,edge+side*3,y-2,p.dark,2);rect(c,edge+side*3,y-4,2,3,p.light);
      }
      glyph(c,x,y,f,p.dark);return;
    }
    for(let i=-9;i<9;i+=3){pixelLine(c,x+i,y+2,x+i+4,y-6,p.dark,2);pixelLine(c,x+i,y-3,x+i+3,y+1,p.mid);rect(c,x+i+2,y-7,1,4,p.light);}
    rect(c,x-2,y-9,5,5,p.dark);glyph(c,x,y-8,f,p.light);
  }
  function flower(c,x,y) {
    rect(c,x-8,y+5,17,3,'#53634e');rect(c,x-6,y+3,13,3,'#c2ac72');rect(c,x-4,y+1,9,3,'#ead59a');
    pixelLine(c,x,y+2,x,y-12,'#635d40',2);pixelLine(c,x,y-1,x-4,y-5,'#476346',2);pixelLine(c,x+1,y-3,x+4,y-6,'#cad49c',2);
    for(const [dx,dy] of [[-3,-1],[1,-3],[3,1],[-1,3]]) {rect(c,x+dx-1,y-11+dy-1,3,3,'#f5e7ad');}
    rect(c,x-1,y-12,3,3,'#e5a45e');star(c,x+6,y-17,'#e7d39d');rect(c,x-7,y-11,1,1,'#f5e7ad');
  }
  function keeper(c,x,y,face=1) {
    rect(c,x-6,y+5,13,3,'#495c4e');rect(c,x-4,y+4,3,3,'#332d36');rect(c,x+2,y+4,3,3,'#332d36');
    rect(c,x-4,y-4,9,9,'#35424a');rect(c,x-4,y-2,4,6,'#536b68');rect(c,x+2,y-1,3,5,'#455b54');
    rect(c,x-3,y-8,8,6,'#2d343c');rect(c,x-1,y-8,6,6,'#e4bb91');rect(c,x+face*2,y-7,1,2,'#44353b');
    rect(c,x-5,y-2,9,2,'#b8574f');rect(c,x-5,y-1,2,4,'#df7963');
    rect(c,x-8,y-10,17,3,'#4f463f');rect(c,x-8,y-11,17,2,'#d2ad75');rect(c,x-5,y-13,11,3,'#b38b60');rect(c,x-3,y-16,6,4,'#e1be82');rect(c,x-1,y-18,3,3,'#e6c890');rect(c,x-4,y-13,9,2,'#aa7553');
    pixelLine(c,x+7,y-4,x+8,y+1,'#745e4a');rect(c,x+6,y,5,5,'#554b3f');rect(c,x+7,y+1,3,3,'#f5cc72');rect(c,x+8,y+1,1,2,'#fff1b6');
  }
  function moss(c,x,y,r) {
    for(let i=0;i<8;i++) {
      const xx=x+r()*25,yy=y+6+r()*12;
      rect(c,xx,yy,3,2,'#405a4c');rect(c,xx+1,yy-2,1,3,'#52705a');
    }
    if(r()>.35) fern(c,x+5+r()*18,y+15,5+r()*7,r,true);
  }
  function render(canvas,stage,rows,state) {
    const c=canvas.getContext('2d');c.imageSmoothingEnabled=false;landscape(c,stage);
    rows.forEach((row,iy)=>[...row].forEach((t,ix)=>{const x=X0+ix*DX,y=Y0+iy*DY,seed=193+iy*41+ix*13+stage*107;
      if(t!=='#')stone(c,x,y,seed);else moss(c,x,y,random(seed));
    }));
    rows.forEach((row,iy)=>[...row].forEach((t,ix)=>{const x=X0+ix*DX+15,y=Y0+iy*DY+10;
      if('abc'.includes(t)) {const f='abc'.indexOf(t);plate(c,x,y,f,Boolean(state.mask&(1<<f)),ix===state.x&&iy===state.y);}
      if('ABC123'.includes(t)){const inv='123'.includes(t), f=(inv?'123':'ABC').indexOf(t);gate(c,x,y,f,Boolean(state.mask&(1<<f))!==inv);}
      if(t==='E')flower(c,x,y);
      if(ix===state.x&&iy===state.y)keeper(c,x,y-('abc'.includes(t)?5:0),state.face);
    }));
  }
  function icon(canvas,kind,f=0) {
    const c=canvas.getContext('2d');c.clearRect(0,0,32,32);
    if(kind==='plate')plate(c,16,18,f);if(kind==='gate'||kind==='open')gate(c,16,21,f,kind==='open');if(kind==='flower')flower(c,16,22);if(kind==='keeper')keeper(c,15,23);
  }
  function cellAt(canvas,clientX,clientY) {
    const b=canvas.getBoundingClientRect();return {x:Math.floor(((clientX-b.left)*W/b.width-X0)/DX),y:Math.floor(((clientY-b.top)*H/b.height-Y0)/DY)};
  }
  return {render,icon,cellAt,palette};
})();
