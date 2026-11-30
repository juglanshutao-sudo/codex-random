/* Switchback Yard. Original pixel landscape and rolling stock, drawn at native resolution. */
(() => {
  'use strict';

  const W = 800, H = 360;
  const tracksY = [206, 260, 314];
  const buffers = [757, 672, 739];
  const pitch = 57, home = 64;
  const colors = {
    1: '#d07151', 2: '#73a6a0', 3: '#dbb36c', 4: '#858bb7',
    5: '#8ca06e', 6: '#c17d91', 7: '#7b9db7', 8: '#bb8e62'
  };
  const mobileEnamels = {
    1:'#f2b89a', 2:'#aed3cb', 3:'#ebce95', 4:'#bfc2e3',
    5:'#c3d0a9', 6:'#e5bac8', 7:'#c1d6e1', 8:'#dfc3aa'
  };
  const ink = '#202a38';
  let plate;
  const digit = {
    '0':['0110','1001','1001','1001','1001','1001','0110'],
    '1':['0010','0110','1010','0010','0010','0010','0111'],
    '2':['0110','1001','0001','0010','0100','1000','1111'],
    '3':['1110','0001','0001','0110','0001','0001','1110'],
    '4':['0010','0110','1010','1010','1111','0010','0010'],
    '5':['1111','1000','1000','1110','0001','0001','1110'],
    '6':['0110','1000','1000','1110','1001','1001','0110'],
    '7':['1111','0001','0010','0010','0100','0100','0100'],
    '8':['0110','1001','1001','0110','1001','1001','0110'],
    '9':['0110','1001','1001','0111','0001','0001','0110'],
    A: ['0110','1001','1001','1111','1001','1001','1001'],
    B: ['1110','1001','1001','1110','1001','1001','1110'],
    C: ['0111','1000','1000','1000','1000','1000','0111'],
    E: ['1111','1000','1000','1110','1000','1000','1111']
  };
  // Raster primitives keep diagonals, cable curves, and type on the same pixel grid.
  function brush(ctx) {
    const rect = (x,y,w,h,c) => {
      ctx.fillStyle=c;
      ctx.fillRect(Math.round(x),Math.round(y),Math.round(w),Math.round(h));
    };
    function line(x,y,X,Y,c,t=1) {
      x=Math.round(x); y=Math.round(y); X=Math.round(X); Y=Math.round(Y);
      const dx=Math.abs(X-x), dy=-Math.abs(Y-y);
      const sx=x<X?1:-1, sy=y<Y?1:-1;
      let err=dx+dy;
      ctx.fillStyle=c;
      for (;;) {
        ctx.fillRect(x,y,t,t);
        if (x===X && y===Y) break;
        const e=err*2;
        if (e>=dy) { err+=dy; x+=sx; }
        if (e<=dx) { err+=dx; y+=sy; }
      }
    }
    function poly(points,c) {
      const lo=Math.ceil(Math.min(...points.map(p=>p[1]))), hi=Math.ceil(Math.max(...points.map(p=>p[1])));
      ctx.fillStyle=c;
      for(let y=lo;y<hi;y++) {
        const hits=[];
        for(let i=0,j=points.length-1;i<points.length;j=i++) {
          const [xa,ya]=points[j], [xb,yb]=points[i], scan=y+.5;
          if ((ya<=scan && yb>scan)||(yb<=scan && ya>scan))
            hits.push(xa+(scan-ya)*(xb-xa)/(yb-ya));
        }
        hits.sort((a,b)=>a-b);
        for(let i=0;i<hits.length-1;i+=2) {
          const left=Math.round(hits[i]);
          ctx.fillRect(left,y,Math.round(hits[i+1])-left,1);
        }
      }
    }
    function oval(x,y,rx,ry,c) {
      for(let h=-ry;h<=ry;h++) {
        const w=Math.round(rx*Math.sqrt(1-(h*h)/(ry*ry)));
        rect(x-w,y+h,2*w+1,1,c);
      }
    }
    function text(str,x,y,scale,c) {
      for(const ch of str) {
        const glyph=digit[ch];
        if(glyph) glyph.forEach((row,r)=>Array.from(row).forEach((v,i)=>{
          if(v==='1') rect(x+i*scale,y+r*scale,scale,scale,c);
        }));
        x+=5*scale;
      }
    }
    return {rect,line,poly,oval,text};
  }

  function random(seed) {
    return () => { seed=(Math.imul(seed,1664525)+1013904223)>>>0; return seed/4294967296; };
  }
  function shade(hex,by) {
    const n=parseInt(hex.slice(1),16);
    const mix=v=>Math.max(0,Math.min(255,Math.round(v*by)));
    return 'rgb('+[mix(n>>16),mix((n>>8)&255),mix(n&255)].join(',')+')';
  }
  function cloud(b,x,y,width,a,h) {
    b.rect(x+width*.22,y-4,width*.39,2,a);
    b.rect(x+width*.13,y-2,width*.55,2,a);
    b.rect(x,y,width,2,a);
    b.rect(x+width*.05,y+2,width*.8,2,h);
    b.rect(x+width*.22,y+4,width*.67,1,h);
    b.rect(x+width*.96,y+1,width*.15,1,a);
  }
  function mountain(b,base,color,seed,height) {
    const rnd=random(seed), path=[[-8,base+6]];
    let y=base-height/2;
    for(let x=-8;x<=850;x+=8+Math.floor(rnd()*19)) {
      y=Math.max(base-height,Math.min(base-2,y+(rnd()-.48)*height*.65));
      path.push([x,y]);
    }
    path.push([850,base+6]); b.poly(path,color);
  }
  function cable(b,x1,y1,x2,y2,sag,c) {
    const segments=32;
    let px=x1,py=y1;
    for(let i=1;i<=segments;i++) {
      const t=i/segments, x=x1+t*(x2-x1),y=y1+t*(y2-y1)+4*sag*t*(1-t);
      b.line(px,py,x,y,c); px=x; py=y;
    }
  }
  function crane(b,x,y,s,col,glint) {
    const point=(a,h)=>[x+a*s,y+h*s];
    const r=(a,h,w,d,c)=>b.rect(x+a*s,y+h*s,w*s,d*s,c);
    const l=(a,h,z,k,c,t=1)=>b.line(...point(a,h),...point(z,k),c,t);
    const p=(pts,c)=>b.poly(pts.map(([a,h])=>point(a,h)),c);
    p([[-17,0],[-12,-40],[-8,-40],[-11,0]],col);
    p([[19,0],[12,-40],[8,-40],[13,0]],col);
    l(-13,-4,12,-36,col,2); l(13,-5,-10,-35,col,2);
    r(-20,-41,39,4,col); r(-10,-48,14,7,col);
    r(-17,-53,15,7,col); r(-15,-52,4,2,glint);
    l(-5,-46,8,-76,col,3); l(8,-76,18,-48,col,2);
    l(-29,-50,70,-70,col,3); l(-28,-46,69,-65,col,2);
    for(let a=-25;a<64;a+=9) {
      const h=-50-(a+29)*.2;
      l(a,h,a+5,h+3,col); l(a+5,h+3,a+9,h-2,col);
    }
    l(8,-76,66,-69,col); l(8,-76,-26,-50,col);
    l(58,-66,58,-36,col); l(59,-66,59,-36,col);
    r(55,-36,8,2,col); r(54,-34,10,1,col);
    r(-17,-42,22,1,glint);
  }
  function tower(b,x,ground) {
    const steel='#374052', sun='#cf917e';
    b.oval(x,ground,28,3,'#343d4a');
    for(const dx of [-14,12]) {b.line(x+dx,ground-42,x+dx*1.5,ground,steel,3);}
    b.line(x-17,ground-3,x+12,ground-38,steel,2);
    b.line(x+18,ground-3,x-12,ground-38,steel,2);
    b.rect(x-20,ground-63,40,23,steel);
    b.poly([[x-23,ground-63],[x-2,ground-75],[x+5,ground-75],[x+23,ground-63]],'#535567');
    b.line(x-23,ground-64,x,ground-75,'#dd9b83');
    b.rect(x-22,ground-64,43,2,steel);
    b.rect(x+4,ground-61,8,19,'#626174');
    b.rect(x+12,ground-61,4,18,'#aa7e79');
    b.rect(x+16,ground-61,2,18,sun);
    for(const dy of [-58,-48,-42]) b.rect(x-19,ground+dy,39,2,'#474a5c');
    b.rect(x-22,ground-40,44,3,steel);
    b.line(x+18,ground-44,x+22,ground-3,'#656069');
    for(let j=0;j<7;j++) b.rect(x+17+j*.4,ground-40+j*5,4,1,'#9c7f78');
    b.rect(x-1,ground-78,2,4,steel);
  }
  function buildScenery() {
    const canvas=document.createElement('canvas'); canvas.width=W; canvas.height=H;
    const b=brush(canvas.getContext('2d')), rnd=random(44931);
    // Eight lengths of evening light, like a screen-printed railway poster.
    const sky=['#5b6084','#686888','#766e8a','#86768e','#977f91','#a88993','#b68f94','#c49794','#d29e94','#dda78f','#e8ae8e','#efb78d'];
    sky.forEach((c,i)=>b.rect(0,i*9,W,10,c));
    for(let i=0;i<460;i++) {
      const band=Math.floor(rnd()*11), x=Math.floor(rnd()*800);
      b.rect(x,(band+1)*9+Math.floor(rnd()*2)-1,1+Math.floor(rnd()*6),1,sky[band]);
    }
    for(const [x,y] of [[53,15],[203,28],[393,12],[699,21],[742,12],[345,37],[248,14]]) b.rect(x,y,1,1,'#cbb4aa');
    cloud(b,-23,42,94,'#a98b99','#c39b9b'); cloud(b,55,28,142,'#827b94','#a38a98');
    cloud(b,261,47,83,'#b89399','#d0a19e'); cloud(b,368,24,104,'#827b91','#9c8795');
    cloud(b,670,40,142,'#ac8d97','#c49b99');
    const sx=570,sy=76,sr=35;
    for(let h=-sr;h<=sr;h++){
      const w=Math.floor(Math.sqrt(sr*sr-h*h));
      if(h>11 && [13,19,20,26,27,28].includes(h)) continue;
      b.rect(sx-w,sy+h,w*2,1,h<0?'#ffdfa6':h<18?'#ffcf98':'#f9bd8c');
    }
    cloud(b,486,60,62,'#ce9e9b','#e2ad9e');
    mountain(b,108,'#b08d98',83,28); mountain(b,115,'#9a8495',413,23);
    mountain(b,119,'#857b90',66,19);
    // Far shore, sawtooth roofs and chimneys.
    for(let i=0;i<132;i++) {
      const x=Math.floor(rnd()*812)-8, y=102+Math.floor(rnd()*15),w=4+Math.floor(rnd()*17);
      b.rect(x,y,w,122-y,'#747487');
      if(i%3===0) b.rect(x+w-4,y-6,2,7,'#777487');
    }
    for(const [x,y,w] of [[330,73,4],[348,84,4],[595,87,4],[607,91,3],[241,91,3]]) {
      b.rect(x,y,w,124-y,'#747187'); b.rect(x-1,y, w+2,2,'#938491');
    }
    const river=['#a3919c','#ae949c','#b0969b','#9a8a99','#908896'];
    river.forEach((c,i)=>b.rect(0,119+4*i,800,4,c));
    for(let i=0;i<190;i++){
      const x=rnd()*800,y=119+rnd()*22;
      b.rect(x,y,rnd()*15+2,1, x>505 && x<625?'#d6ac9e':(i%3?'#bb9ea3':'#958c9a'));
    }
    // Distant deck truss bridge, cargo vessel and its stacked containers.
    b.rect(348,112,207,3,'#797384');
    for(let x=351;x<551;x+=25) {
      b.line(x,112,x+12,102,'#88808d'); b.line(x+12,102,x+24,112,'#88808d');
      b.rect(x+12,114,4,8,'#847c88');
    }
    b.poly([[34,119],[119,119],[112,124],[47,124]],'#62687d');
    for(let i=0;i<9;i++) b.rect(48+7*i,114-(i%3?0:3),6,5+(i%3?0:3),i%2?'#9d7e84':'#8e7a83');
    b.rect(38,110,8,9,'#737488'); b.rect(40,106,4,4,'#7e7987');
    crane(b,147,127,1.04,'#595e77','#ad8b92');
    crane(b,242,125,.72,'#757286','#b58d91');
    b.poly([[0,139],[75,135],[184,138],[280,131],[421,135],[491,129],[588,136],[800,123],[800,155],[0,155]],'#515968');
    for(let i=0;i<75;i++){
      const x=rnd()*805,y=135+rnd()*10; b.rect(x,y,1+rnd()*8,1,'#626775');
    }
    // Embankment cut; the nearest buildings have lit, irregular windows.
    b.rect(0,148,W,H-148,'#3b444d');
    b.rect(0,148,W,5,'#65636b');
    b.rect(0,154,W,1,'#2f3944');
    b.rect(0,157,W,2,'#4b5059');
    tower(b,637,148);
    b.poly([[693,120],[731,106],[807,106],[814,129],[693,129]],'#4b5263');
    b.line(693,119,731,105,'#d49683',2); b.rect(730,105,70,2,'#ba8b81');
    b.rect(696,122,104,30,'#424a59'); b.rect(696,122,104,2,'#333e4e');
    for(let i=0;i<8;i++){
      const xx=701+i*13;
      b.rect(xx,127,8,8,'#363f4f'); b.rect(xx+1,129,5,3,i%3===0?'#ddad77':'#8d8381');
      b.rect(xx+3,128,1,5,'#50515c');
    }
    b.rect(754,139,34,13,'#333e4b');
    for(let y=140;y<151;y+=3)b.rect(755,y,32,1,'#505463');
    // Shunter's cabin at the left, roof vent, timber siding, lit office.
    b.rect(15,136,104,30,'#3a4352');
    b.poly([[8,137],[27,125],[101,125],[124,137]],'#495162');
    b.line(9,136,27,124,'#c48b7c'); b.rect(27,124,73,2,'#a48079');
    b.rect(9,136,115,3,'#303b4b'); b.rect(26,117,5,9,'#5d5b66'); b.rect(24,116,9,2,'#a1827e');
    for(let i=0;i<22;i++) b.rect(17+i*5,140,1,25,'#414957');
    for(let i=0;i<4;i++){
      b.rect(27+15*i,143,11,11,'#293642'); b.rect(28+15*i,144,9,8,i===2?'#cb9b6b':'#f0bb79');
      b.rect(32+15*i,144,1,8,'#625951'); b.rect(28+15*i,147,9,1,'#766257');
    }
    b.rect(91,142,15,23,'#263440'); b.rect(93,144,11,18,'#4e5157'); b.rect(96,146,6,6,'#a38872');
    b.rect(10,165,113,4,'#283640'); b.rect(12,165,109,1,'#83776f');
    // Bollards, quayside fencing, overhead telegraph lines.
    for(let x=138;x<599;x+=16){b.rect(x,145,2,9,'#434954');b.rect(x,145,2,2,'#9b8c88');}
    b.rect(138,149,449,1,'#656470');
    for(let i=0;i<8;i++){
      const x=176+i*26;
      b.rect(x,151,19,7,i%2?'#58565e':'#646069');
      b.rect(x,151,19,1,'#9c8279');
      for(let w=2;w<18;w+=4)b.rect(x+w,153,1,4,'#494d58');
    }
    const poles=[[1,83],[191,117],[402,107]];
    for(const [x,y] of poles){
      b.rect(x,y,3,162-y,'#4b4a58');b.rect(x-6,y+2,16,2,'#50505e');
      b.rect(x-5,y,2,3,'#716975'); b.rect(x+6,y,2,3,'#716975');
    }
    for(let i=1;i<poles.length;i++){
      const [x,y]=poles[i-1],[xx,yy]=poles[i];
      cable(b,x-4,y+2,xx-4,yy+2,10,'#686477');
      cable(b,x+6,y+3,xx+6,yy+3,14,'#777083');
    }
    // Fine ballast, drainage, boardwalks and weeds. Vary density in strips.
    for(const [x,y,w,h,c] of [[0,171,800,48,'#3e4650'],[0,219,800,53,'#3a444c'],[0,272,800,57,'#37424a'],[0,329,800,31,'#343f47']]) b.rect(x,y,w,h,c);
    for(let i=0;i<3200;i++){
      const x=rnd()*W,y=159+rnd()*199,col=['#414951','#3e4750','#46505a','#353e48','#4a5056'][i%5];
      b.rect(x,y,(i%5===0?2+rnd()*4:1),1,col);
    }
    for(let i=0;i<45;i++){
      const x=rnd()*800, y=161+rnd()*187;
      if(Math.min(...tracksY.map(ty=>Math.abs(y-ty)))<14) continue;
      b.line(x,y,x-2,y-3,'#505b56'); b.rect(x+1,y-5,1,5,'#5a6059');
      b.line(x+2,y,x+5,y-4,'#4e5955');
    }
    return canvas;
  }
  function pathY(x,track){
    const t=Math.max(0,Math.min(1,(x-253)/125));
    return 260+(tracksY[track]-260)*(t*t*(3-2*t));
  }
  function road(b,track,x0,x1) {
    const top='#86878a', bottom='#aca597';
    for(let x=x0;x<=x1;x++) {
      const y=Math.round(pathY(x,track));
      b.rect(x,y-2,1,11,'#333b44');
    }
    for(let x=x0;x<=x1;x+=6){
      const y=Math.round(pathY(x,track));
      b.line(x,y-2,x-3,y+8,'#292f38',2);
      b.line(x+1,y-2,x-2,y+7,'#726760');
    }
    for(const [off,col] of [[0,top],[5,bottom]]){
      for(let x=x0;x<x1;x++) {
        const y=pathY(x,track), ny=pathY(x+1,track);
        b.line(x,y+off+1,x+1,ny+off+1,'#262e39',2);
        b.line(x,y+off,x+1,ny+off,col);
      }
    }
  }
  function fixture(b,x,y,active,c,scale) {
    const width=4*scale+10, height=7*scale+6, left=x-width/2, top=y-9-height;
    b.rect(x-5,y-3,11,2,'#272f3b');
    b.rect(x-2,top+height,4,8,'#26303b');
    b.rect(left-1,top-1,width+2,height+2,'#202a34');
    b.rect(left,top,width,height,active?'#ffca76':'#a6aca4');
    if(active){
      b.rect(left+1,top+1,width-2,1,'#ffe4a0');
      b.rect(left+1,top+height-2,width-2,1,'#cd985d');
    } else {
      b.rect(left+1,top+1,width-2,height-2,'#30424b');
    }
    b.text(c,x-2*scale,top+3,scale,active?'#343032':'#e2dfcb');
  }
  function bumper(b,x,y) {
    b.line(x-6,y+5,x,y-4,'#222e39',3);b.line(x+5,y+5,x+2,y-4,'#27323c',3);
    b.rect(x-3,y-7,8,4,'#ae755e'); b.rect(x-2,y-7,6,1,'#e5aa77');
  }
  function tracksPlate() {
    const c=buildScenery(), b=brush(c.getContext('2d'));
    for(let t=0;t<3;t++)road(b,t,249,buffers[t]+5);
    road(b,1,0,250);
    // A row of shallow yard lights behind the operating track.
    for(const x of [168,504,775]) {
      b.rect(x,131,2,39,'#3d4652'); b.rect(x-2,169,5,2,'#293945');
      b.rect(x,128,2,4,'#50535f'); b.line(x-9,126,x,129,'#4a4e5b',2);
      b.rect(x-13,126,7,2,'#555460'); b.rect(x-12,128,5,2,'#ffd28a');
    }
    // A lampman's tricycle, its little shelter lamp, and parked service drums.
    b.rect(22,201,46,2,'#2b3841');b.rect(25,202,38,1,'#70706b');
    for(const x of [30,42]){
      b.oval(x,198,4,4,'#26333f');b.oval(x,198,2,2,'#647077');
      b.oval(x,198,1,1,'#303d47');
    }
    b.line(30,198,35,192,'#ae7e5d');b.line(35,192,42,198,'#b98966');b.rect(30,197,12,1,'#bc946e');
    b.rect(33,190,4,2,'#4c5356');b.line(40,196,39,189,'#a9a28c');b.rect(38,189,4,1,'#c3b19b');
    for(const [x,y] of [[54,191],[61,192]]){
      b.rect(x,y,5,9,'#485660');b.rect(x,y,5,1,'#9a8e79');b.rect(x,y+4,5,1,'#6d7373');
    }
    // The illuminated guard's window overlooks the headshunt.
    b.rect(11,222,5,15,'#2e3842'); b.rect(9,236,9,2,'#29343d');
    b.rect(7,207,13,17,'#283340'); b.rect(9,209,9,6,'#3c4650');
    b.rect(11,210,4,3,'#ec9963');b.rect(12,210,2,1,'#ffe2a0');
    b.rect(9,217,9,5,'#3c4650'); b.rect(12,218,3,2,'#616b66');
    // Point machine and rods, a low fore-platform and timber warning edge.
    b.rect(241,270,13,4,'#2a3540'); b.rect(243,269,10,2,'#9b8973');
    b.line(252,270,271,264,'#827970');
    b.poly([[0,353],[40,337],[168,337],[157,343],[41,343],[0,359]],'#50535a');
    b.line(0,352,40,336,'#af9476');b.rect(40,336,129,1,'#a9987d');
    for(let x=46;x<162;x+=13)b.rect(x,338,6,1,'#aa956e');
    // Salvaged wheelsets and rail lengths on the foreground service apron.
    b.poly([[0,352],[40,337],[169,337],[144,360],[0,360]],'#303a42');
    b.line(0,352,40,336,'#aa9277');b.rect(40,336,129,1,'#a9987d');
    for(let x=45;x<160;x+=12)b.rect(x,338,6,2,'#ab9268');
    for(const [x,y] of [[13,350],[29,347],[44,352]]){
      b.rect(x,y,14,2,'#202e38');
      for(const d of [0,11]){
        b.oval(x+d,y,3,5,'#26313b'); b.line(x+d+1,y-3,x+d+2,y+2,'#555c60');
      }
    }
    for(let j=0;j<3;j++){
      const y=348+j*3; b.rect(74-j*3,y,53,2,'#232f39');b.rect(74-j*3,y,53,1,'#677072');
    }
    b.rect(665,346,112,2,'#303b44');
    for(let x=662;x<775;x+=11)b.rect(x,345,2,4,'#596065');
    for(let t=0;t<3;t++) bumper(b,buffers[t],tracksY[t]);
    return c;
  }
  function chassis(b,x,y) {
    b.rect(x-29,y-6,58,2,'#242b34'); b.rect(x-26,y-7,52,3,'#1f2933');
    b.rect(x-21,y-4,11,3,'#222b33'); b.rect(x+10,y-4,11,3,'#222b33');
    for(const dx of [-20,-12,12,20]){
      b.rect(x+dx-2,y-4,5,5,'#202731'); b.rect(x+dx-1,y-3,3,3,'#6d7174'); b.rect(x+dx,y-2,1,1,'#313943');
    }
  }
  function wagon(b,x,y,id,scale) {
    x=Math.round(x);y=Math.round(y);
    const paint=colors[id]||colors[1], shadow=shade(paint,.59),mid=shade(paint,.83),edge=shade(paint,1.2);
    const r=(a,h,w,d,c)=>b.rect(x+a,y+h,w,d,c);
    const p=(pts,c)=>b.poly(pts.map(([a,h])=>[x+a,y+h]),c);
    const l=(a,h,z,k,c,w)=>b.line(x+a,y+h,x+z,y+k,c,w);
    const box=(ht)=>{
      r(-26,-ht,52,ht-6,ink); r(-25,-ht+1,50,ht-8,shadow);
      r(-24,-ht+2,48,ht-11,paint); r(-25,-ht+1,50,2,edge);
      r(-24,-ht+4,2,ht-13,mid); r(22,-ht+3,2,ht-12,shadow);
    };
    for(let i=0;i<2;i++) r(-25+i*3,2+i,50-i*4,1,'#303944');
    chassis(b,x,y);
    switch(id){
      case 2: { // Petrol tank wagon with a catwalk and two retaining straps.
        p([[-25,-13],[-25,-23],[-21,-28],[-17,-30],[16,-30],[21,-28],[25,-23],[25,-13],[21,-9],[-20,-9]],ink);
        p([[-24,-14],[-24,-22],[-20,-27],[-15,-28],[16,-28],[21,-26],[24,-22],[24,-15],[19,-10],[-19,-10]],paint);
        r(-21,-15,43,4,mid); r(-17,-28,34,3,edge); r(-20,-25,40,2,shade(paint,1.12));
        for(const a of [-14,14]) {r(a,-28,3,18,shadow);r(a,-27,1,17,edge);}
        r(-5,-33,10,4,ink);r(-4,-32,8,1,edge);
        for(const a of [-3,11])r(a,-35,1,4,ink);r(-3,-35,15,1,ink);
        break;
      }
      case 3: { // Coal hopper.
        p([[-24,-25],[-20,-29],[-13,-31],[-9,-29],[-2,-32],[5,-30],[14,-31],[23,-26]],'#29313b');
        r(-18,-29,5,1,'#677074'); r(-2,-31,4,1,'#7e8280');
        p([[-26,-27],[26,-27],[23,-13],[16,-8],[-17,-8],[-23,-13]],ink);
        p([[-25,-25],[25,-25],[22,-14],[16,-10],[-17,-10],[-22,-14]],paint);
        r(-25,-26,50,3,edge);
        for(const a of [-21,-13,11,20])l(a,-22,a*.78,-12,shadow,2);
        break;
      }
      case 5: { // Timber wagon.
        r(-25,-15,50,6,mid);r(-24,-16,48,2,edge);
        for(const [a,h,w] of [[-21,-22,45],[-22,-26,43],[-18,-30,39]]) {
          r(a,h,w,5,'#715c4d');r(a+1,h,w-2,2,'#bc936d');r(a+3,h+3,w-5,1,'#8e735b');
        }
        for(const a of [-22,-14,13,21]) {r(a,-30,2,18,shadow);r(a,-30,1,17,edge);}
        break;
      }
      case 8: { // Gondola carrying two drums of cable.
        for(const a of [-13,12]) {
          b.oval(x+a,y-22,10,9,'#393b42');b.oval(x+a,y-22,7,7,'#978169');
          b.oval(x+a,y-22,5,5,'#534e4c');b.oval(x+a,y-22,2,2,'#ad9473');
        }
        box(21);for(let a=-22;a<25;a+=7)r(a,-18,2,9,shadow);
        break;
      }
      default: {
        const ht=(id===4?31:id===6?30:29);box(ht);
        r(-27,-ht,54,2,ink);r(-25,-ht,50,1,edge);
        for(let a=-20;a<=21;a+=id===4?4:7)r(a,-ht+5,1,ht-14,mid);
        if(id===6) for(const a of [-22,13]) for(let h=-24;h<-15;h+=3)r(a,h,10,1,shadow);
        if(id===1||id===7){
          r(-11,-ht+4,23,ht-13,shadow);r(-10,-ht+5,21,ht-15,mid);
          l(-9,-ht+5,8,-11,paint,2);
          if(id===7){r(-22,-24,7,9,shadow);for(let h=-23;h<-15;h+=2)r(-21,h,5,1,edge);}
        }
        r(20,-ht+5,1,ht-14,shadow);r(23,-ht+5,1,ht-14,shadow);
        for(let h=-ht+6;h<-10;h+=4)r(20,h,4,1,edge);
      }
    }
    // Enamel running-number plate has the same position on every wagon.
    const numberWidth=9*scale, numberHeight=7*scale;
    const plateWidth=numberWidth+8, plateHeight=numberHeight+5;
    const top=-7-plateHeight, left=-Math.floor(plateWidth/2);
    r(left,top,plateWidth,plateHeight,ink);
    r(left+1,top+1,plateWidth-2,plateHeight-2,scale>2?mobileEnamels[id]:'#efdbb4');
    b.text(String(id).padStart(2,'0'),x+left+4,y+top+3,scale,'#29323a');
  }
  function locomotive(b,x,y,phase) {
    x=Math.round(x);y=Math.round(y);
    const r=(a,h,w,d,c)=>b.rect(x+a,y+h,w,d,c);
    const l=(a,h,z,k,c,w)=>b.line(x+a,y+h,x+z,y+k,c,w);
    chassis(b,x,y);
    // Box cab and tall hood of a 1960s orange diesel switcher.
    r(-30,-9,58,4,'#29343c');r(-30,-10,58,2,'#e1b97d');
    r(-22,-30,18,20,'#a9553c');r(-23,-34,21,11,'#e4aa72');
    r(-24,-35,22,2,'#222f3c');r(-23,-36,20,1,'#e5bd88');
    r(-21,-32,7,8,'#293c49');r(-20,-31,4,4,'#99a9a8');r(-12,-32,6,8,'#293c49');r(-11,-31,3,4,'#8b9c9e');
    r(-22,-20,17,2,'#f2be7a');r(-20,-14,5,2,'#774a43');
    r(-5,-24,28,13,'#c87346');r(-5,-25,28,2,'#ffd08a');r(-5,-15,28,3,'#813f36');
    for(let a=0;a<12;a+=3)r(a,-21,1,6,'#744d42');
    r(8,-29,3,5,'#303840');r(7,-30,5,2,'#676664');
    r(20,-23,4,5,'#8c503b');r(23,-23,4,3,'#ffdc97');r(24,-23,2,2,'#fff2ba');
    r(22,-15,4,5,'#ece0b0');l(21,-12,24,-15,'#3d4244');l(23,-10,26,-13,'#3d4244');
    l(28,-12,28,-22,'#9c9983');l(24,-22,28,-22,'#c1b597');
    l(-27,-11,-27,-23,'#a6a18a');l(-27,-23,-23,-23,'#c1b597');
    r(-28,-4,6,2,'#726857');
    const tick=Math.floor((phase||0)*5);
    for(let i=0;i<3;i++){
      const t=(i+tick/5)%3;
      b.rect(x+8-t*4,y-33-t*3,2+t,1,'#626876');
    }
  }
  function positions(state){
    const at={};
    state.head.forEach((id,i)=>at[id]={x:home+pitch*(i+1),y:260});
    state.tracks.forEach((cars,t)=>cars.forEach((id,i)=>{
      at[id]={x:buffers[t]-33-pitch*(cars.length-1-i),y:tracksY[t]};
    }));
    return at;
  }
  function animate(m) {
    const before=positions(m.from), after=positions(m.to);
    const t=Math.max(0,Math.min(1,m.progress)), smooth=v=>v*v*(3-2*v);
    const pull=m.move.dir==='pull', track=m.move.track, n=m.move.count;
    const pickup=pull?m.from.tracks[track].slice(0,n):m.from.head.slice(-n);
    const riding=new Set(pickup);
    const head=new Set(pull?m.from.head:m.to.head);
    // Travel out, couple at a stationary siding, and return to the headshunt.
    const first=pickup[0], displacement=pull?before[first].x-after[first].x:after[first].x-before[first].x;
    const outward=t<.48?smooth(t/.48):t<.52?1:1-smooth((t-.52)/.48);
    const shift=outward*displacement;
    const loc={x:home+shift,y:pathY(home+shift,track),id:0};
    const pieces=[loc];
    for(const [k,start] of Object.entries(before)){
      const id=Number(k);
      if(head.has(id)||(riding.has(id)&&(pull?t>.5:t<.5))){
        const origin=(pull?after:before)[id],x=origin.x+shift;
        pieces.push({id,x,y:pathY(x,track)});
      } else {
        const fixed=riding.has(id)?(pull?before:after)[id]:start;
        pieces.push({id,...fixed});
      }
    }
    return pieces;
  }
  function draw(canvas,state,options={}) {
    if(canvas.width!==W)canvas.width=W;
    if(canvas.height!==H)canvas.height=H;
    const ctx=canvas.getContext('2d');ctx.imageSmoothingEnabled=false;
    if(!plate)plate=tracksPlate();
    ctx.drawImage(plate,0,0);const b=brush(ctx);
    const drawnWidth=canvas.getBoundingClientRect().width || W;
    const scale=drawnWidth<430?4:drawnWidth<600?3:2;
    const track=Number.isInteger(options.track)?options.track:0;
    for(let t=0;t<3;t++)fixture(b,389,tracksY[t]-2,t===track,'ABC'[t],scale);
    // The switch blade picks up the same warm light as the selected siding sign.
    for(let x=251;x<=404;x++){
      const y=pathY(x,track);
      b.rect(x,y,1,2,x<381?'#e1b476':'#b6a083');
    }
    b.rect(243,266,5,3,'#ecc381');
    const pieces=options.motion?animate(options.motion):[
      {id:0,x:home,y:260},...Object.entries(positions(state)).map(([id,p])=>({id:Number(id),...p}))
    ];
    pieces.sort((a,c)=>a.y-c.y||a.x-c.x);
    for(const car of pieces) {
      if(car.id)wagon(b,car.x,car.y,car.id,scale);
      else locomotive(b,car.x,car.y,options.phase||0);
    }
  }
  function trackAt(canvas,event) {
    const r=canvas.getBoundingClientRect();
    const x=(event.clientX-r.left)*W/r.width, y=(event.clientY-r.top)*H/r.height;
    if(x<374||y<169||y>332)return -1;
    for(let i=0;i<3;i++)if(y<tracksY[i]+17)return i;
    return -1;
  }
  globalThis.YardArt={draw,trackAt,colors,width:W,height:H};
})();
