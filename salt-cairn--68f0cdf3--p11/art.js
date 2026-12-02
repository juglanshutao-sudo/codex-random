// A deterministic, two-plate coastal print. Tide changes the sun and water level.
function drawCoast(turn) {
  const canvas = document.querySelector("#coast");
  const width=canvas.clientWidth, height=canvas.clientHeight, dpr=Math.min(devicePixelRatio,2);
  if (!width || !height) return;
  canvas.width=Math.round(width*dpr); canvas.height=Math.round(height*dpr);
  const c=canvas.getContext("2d"), W=1100, H=200;
  c.scale(width*dpr/W,height*dpr/H);
  let r=867;
  function ran(){ r=(Math.imul(r,1664525)+1013904223)>>>0;return r/4294967296;}
  function poly(coords, color) {
    c.fillStyle=color;c.beginPath();coords.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.closePath();c.fill();
  }
  function line(x,y,xx,yy,color,w=1){
    c.strokeStyle=color;c.lineWidth=w;c.beginPath();c.moveTo(x,y);c.lineTo(xx,yy);c.stroke();
  }
  function band(top,depth,ink,step){
    for(let y=top;y<top+depth;y+=step) for(let x=285+ran()*38;x<W;x+=10+ran()*37)
      line(x,y,x+3+ran()*19,y+ran()*.7,ink,.55+ran()*.8);
  }
  c.fillStyle="#e9e3cc";c.fillRect(0,0,W,H);
  const sky=c.createLinearGradient(0,0,0,H);sky.addColorStop(0,"#ecddbb");sky.addColorStop(.68,"#f5d8b6");sky.addColorStop(1,"#e7bca4");
  c.fillStyle=sky;c.fillRect(0,0,W,H);
  const sunX=818+(turn-1)*12,sunY=61+(turn-1)*5;
  const sunR=38*height*W/(width*H);
  c.fillStyle="#d96743";c.beginPath();c.ellipse(sunX,sunY,sunR,38,0,0,Math.PI*2);c.fill();
  for(let i=0;i<9;i++)line(sunX-sunR,sunY+14+i*2.6,sunX+sunR,sunY+14+i*2.6,"#f2d5b2",.55);
  poly([[320,132],[376,126],[410,127],[450,122],[510,125],[544,111],[562,112],[587,108],[606,110],[636,101],[658,101],[690,88],[703,92],[719,88],[746,96],[764,96],[785,102],[803,101],[818,105],[837,99],[859,94],[890,100],[920,96],[945,85],[962,79],[981,84],[1000,81],[1041,62],[1056,61],[1080,69],[1100,73],[1100,147],[320,147]],"#b1a28e");
  poly([[300,137],[460,128],[570,125],[630,117],[690,111],[730,117],[760,115],[801,123],[847,116],[891,119],[916,111],[944,105],[967,107],[994,100],[1016,101],[1039,93],[1066,98],[1100,86],[1100,148]],"#748981");
  const tide=131+Math.sin(turn*.8)*2;
  poly([[250,tide+1],[1100,tide-5],[1100,200],[180,200]],"#aab8a1");band(tide+1,34,"#e5dcc0",3);
  function heap(x,y,w,h,shade){
    const pts=[[x-w/2,y]];
    let crest=[];
    for(let i=1;i<=37;i++){
      const f=i/38;
      const yy=y-h*(f<.5?f*2:(1-f)*2)**.87+(ran()-.5)*2.6;
      crest.push(yy);pts.push([x-w/2+w*f,yy]);
    }
    pts.push([x+w/2,y]);poly(pts,"#f9edcd");
    poly([[x,y-h],[x+w*.08,y-h*.65],[x+w*.13,y-h*.57],[x+w*.15,y-h*.43],[x+w*.28,y-h*.2],[x+w*.5,y],[x+w*.04,y],[x-w*.02,y-h*.22],[x+w*.01,y-h*.52]],shade);
    c.save();c.beginPath();pts.forEach(([a,b],i)=>i?c.lineTo(a,b):c.moveTo(a,b));c.clip();
    for(let i=0;i<w*2.3;i++){const xx=x-w/2+ran()*w,yy=y-h+ran()*h;line(xx,yy,xx+ran()*2.4,yy+ran()*1.4,"rgba(73,75,62,.40)",.65);}
    for(let k=0;k<18;k++){let px=x+(ran()-.5)*w*.28,py=y-h+ran()*h*.55;
      for(let j=0;j<3;j++){let xx=px-(1+ran())*w*.022,yy=py+ran()*h*.11;line(px,py,xx,yy,"rgba(124,120,100,.47)",.8);px=xx;py=yy;}}
    c.restore();line(x-w*.5,y,x+w*.53,y,"#465a51",1.4);
  }
  heap(550,139,115,30,"#a6a897");heap(606,139,95,36,"#a6a897");
  heap(901,137,160,52,"#a6a897");heap(962,139,104,39,"#a6a897");
  // Timber shed and tide gauge on the far bank.
  poly([[696,123],[737,123],[737,139],[696,139]],"#53665b");
  poly([[688,124],[701,115],[733,115],[745,124]],"#384f49");
  for(let x=699;x<736;x+=4)line(x,125,x,139,"#bcc1a5",.7);
  line(750,113,750,140,"#344e49",2);line(746,118,756,118,"#344e49",1);
  // Flat pans converge towards a distant embankment.
  poly([[0,182],[677,146],[1004,151],[351,200],[0,200]],"#dfaa92");
  poly([[417,200],[1001,153],[1100,157],[1100,164],[773,200]],"#8eaaa1");
  poly([[786,200],[1100,167],[1100,200]],"#c47e68");
  for(let i=0;i<900;i++){
    const x=320+ran()*800,y=140+ran()*62;
    if(ran()<.43)line(x,y,x+ran()*13,y,"rgba(245,231,198,.62)",.85);
  }
  line(160,200,696,147,"#58685a",2);line(460,200,1005,152,"#51685f",3);
  line(780,200,1101,166,"#53675b",2.5);line(554,146,1101,155,"#455f53",2);
  for(const [x,y] of [[482,160],[689,180],[936,183],[1053,167],[1019,153]]) {
    line(x,y-11,x,y+1,"#46564a",2);line(x+3,y-5,x+3,y+2,"#46564a",1);
  }
  for(const [x,y,s] of [[630,45,1],[653,40,.68],[689,59,.86],[718,49,.51],[963,37,.67],[981,42,.39]]){
    c.beginPath();c.moveTo(x-6*s,y-2*s);c.quadraticCurveTo(x-2*s,y-3*s,x,y+1*s);c.quadraticCurveTo(x+2*s,y-3*s,x+6*s,y-2*s);c.strokeStyle="#49564c";c.lineWidth=1.5;c.stroke();
  }
  const fade=c.createLinearGradient(210,0,530,0);fade.addColorStop(0,"#eae3cb");fade.addColorStop(1,"rgba(234,227,203,0)");
  c.fillStyle=fade;c.fillRect(0,0,W,H);
  for(let k=0;k<24000;k++){c.fillStyle=ran()>.5?"rgba(75,58,24,.055)":"rgba(255,251,226,.16)";c.fillRect(ran()*W,ran()*H,ran()*1.5+.3,ran()*.9+.3);}
}
