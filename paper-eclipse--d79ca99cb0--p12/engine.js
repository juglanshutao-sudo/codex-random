/* Paper Eclipse. All coordinates face the mirror as the author sees the character. */
'use strict';
const Paper = (() => {
  const inks = {umber:'#382f32', vermilion:'#d45635', clay:'#ae3d2e', cream:'#fff0cc', gold:'#e5aa31', pine:'#194e49'};
  const paper = '#fbf1d6', green = '#224e47', R = 60, outer = 87;
  const round = x => Math.round(x*1000)/1000;
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
  const polygon = (ink, points) => ({ink, points:points.map(p=>p.map(round))});
  const clamp = v => Math.max(0, Math.min(100,v));
  function fox(t) {
    const wave = Math.sin(t), lift = (1-Math.cos(t))/2, bob=-8*lift, stride=9*wave;
    const body = (ink, points) => polygon(ink, points.map(([x,y])=>[x,y+bob]));
    const tail=(ink, points)=>body(ink, points.map(([x,y])=>[x,y+(28-x)*wave*.28]));
    const mothX=84+6*Math.cos(t), mothY=19+4*Math.sin(t);
    return [
      tail('clay',[[39,53],[25,49],[10,28],[7,44],[16,60],[31,66],[42,61]]),
      tail('cream',[[10,28],[7,44],[13,53],[15,44],[20,45]]),
      body('clay',[[39,57],[48,60],[43+stride,76-5*lift],[34+stride,82-5*lift],[29+stride,81-5*lift],[37+stride,74]]),
      body('clay',[[63,53],[72,52],[71-stride,69],[79-stride,72],[78-stride,75],[65-stride,73]]),
      body('vermilion',[[29,52],[37,45],[54,45],[65,38],[76,43],[70,55],[59,62],[43,66],[32,62]]),
      body('vermilion',[[38,60],[49,60],[52-stride,74-4*lift],[44-stride,84-4*lift],[37-stride,85-4*lift],[44-stride,76]]),
      body('vermilion',[[56,57],[66,53],[72+stride,62],[82+stride,59],[85+stride,62],[73+stride,68],[65,65]]),
      body('clay',[[62,43],[57,30],[68,35],[75,35],[77,41]]),
      body('vermilion',[[66,41],[69,24],[77,34],[80,39],[91,43],[79,50],[68,52],[60,48]]),
      body('cream',[[71,46],[77,40],[83,42],[91,43],[79,50],[68,52]]),
      body('umber',[[86,42],[92,42],[90,45]]),
      body('umber',[[77,37],[79,37],[79,39],[77,39]]),
      polygon('gold',[[mothX,mothY],[mothX-6,mothY-4-2*wave],[mothX-4,mothY+2],[mothX,mothY+3],[mothX+6,mothY-3+2*wave]])
    ];
  }
  function example(){
    return {format:'paper-eclipse/1', title:'Moth Chase', fps:8,
      frames:Array.from({length:12},(_,i)=>fox(i*Math.PI/6))};
  }
  function validate(s) {
    if (!s || s.format!=='paper-eclipse/1') throw Error('文件类型或版本不匹配');
    if (typeof s.title!=='string'||!s.title.trim()||Array.from(s.title).length>48||/[\u0000-\u001f\u007f]/.test(s.title)) throw Error('作品名需为 1–48 个可打印字符');
    if (!Number.isInteger(s.fps)||s.fps<1||s.fps>18) throw Error('帧率范围为每秒 1–18 帧');
    if (!Array.isArray(s.frames)||s.frames.length<6||s.frames.length>16) throw Error('需要 6–16 帧');
    for (const [i,frame] of s.frames.entries()){
      if (!Array.isArray(frame)||frame.length>32) throw Error('第 '+(i+1)+' 帧最多容纳 32 个色块');
      for (const shape of frame) {
        if (!shape||typeof shape.ink!=='string'||!Object.hasOwn(inks,shape.ink)||!Array.isArray(shape.points)||shape.points.length<3||shape.points.length>80) throw Error('第 '+(i+1)+' 帧的色块定义无效');
        if (shape.points.some(p=>!Array.isArray(p)||p.length!==2||p.some(v=>!Number.isFinite(v)||v<0||v>100))) throw Error('顶点坐标须落在 0–100');
      }
    } return s;
  }
  const guideRadius = 73.7, guideStroke = .25, slotInner = 74, slotStroke = .22;
  function size(n) {
    // At half-width h, the outer corner has radius hypot(R+h,h).
    // Keep the whole square inside the nearest ink edge, including a print margin.
    const limit = Math.min(guideRadius-guideStroke/2, slotInner-slotStroke/2)-.5;
    const radialSide = Math.sqrt(2*limit*limit-R*R)-R;
    const tangent = Math.tan(Math.PI/n);
    const sectorSide = .94*2*R*tangent/(1+tangent);
    return Math.min(radialSide,sectorSide);
  }
  const art = frame => frame.map((s,i)=>'<polygon data-layer="'+i+'" fill="'+inks[s.ink]+'" points="'+s.points.map(p=>p.join(',')).join(' ')+'"/>').join('');
  function buildPlate(s,id='plate') {
    const n=s.frames.length, side=size(n);
    const cell = (f,i) => '<g transform="rotate('+round(i*360/n)+')">'+
      '<rect x="-0.75" y="-84" width="1.5" height="10" fill="white" stroke="#242c2a" stroke-width="'+slotStroke+'"/>'+
      '<g transform="translate(0 -60) scale('+(-side/100)+' '+(side/100)+') translate(-50 -50)">'+art(f)+'</g>'+
      '<text x="0" y="-38" fill="'+green+'" font-size="2.5" text-anchor="middle" font-family="monospace">'+String(i+1).padStart(2,'0')+'</text></g>';
    return '<g id="'+id+'"><circle r="87" fill="'+paper+'" stroke="#223e39" stroke-width=".36"/>'+
      '<circle r="85.3" fill="none" stroke="'+green+'" stroke-width=".6"/>'+
      '<circle r="'+guideRadius+'" fill="none" stroke="#b9b899" stroke-width="'+guideStroke+'"/>'+
      '<circle r="35.7" fill="none" stroke="#9caa8b" stroke-width=".35" stroke-dasharray=".65 1.1"/>'+
      s.frames.map(cell).join('')+
      '<circle r="28" fill="'+green+'"/><circle r="26.6" fill="none" stroke="#d0b76b" stroke-width=".32"/>'+
      '<g font-family="Georgia,serif" text-anchor="middle" fill="'+paper+'"><text y="-9" font-size="4.6">PAPER</text><text y="12" font-size="4.6">ECLIPSE</text></g>'+
      '<circle r="1.5" fill="white" stroke="#28362f" stroke-width=".22"/></g>';
  }
  function xml(body,view,w,h,attrs='') {
    return '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="'+view+'" width="'+w+'" height="'+h+'" '+attrs+'>'+body+'</svg>';
  }
  function sheet(s) {
    validate(s);
    const text=(x,y,fs,content,attrs='')=>'<text x="'+x+'" y="'+y+'" font-size="'+fs+'" '+attrs+'>'+esc(content)+'</text>';
    let titleSize=Math.min(10,170/Array.from(s.title).length);
    const headings='<g font-family="sans-serif" fill="'+green+'">'+text(16,19,3,'PAPER ECLIPSE   /   ANIMATION PLATE')+
      text(16,36,titleSize,s.title,'font-family="serif"')+text(16,45,3,s.frames.length+' cells   ·   '+s.fps+' fps   ·   Ø 174 mm   ·   1.5 × 10 mm slots')+'</g>';
    const foot='<g font-family="sans-serif" fill="'+green+'">'+text(16,239,4,'Print actual size · A4 portrait')+
      text(16,248,3.2,'Measure the 50 mm rule. Cut the outer circle and remove each white slot.')+
      text(16,254,3.2,'Pierce the centre and mount loosely. Face the artwork toward a mirror.')+
      text(16,260,3.2,'Look through a slot from the back. Spin clockwise as seen from the back.')+
      '<path d="M16 273 v4 m0 -2 h50 m0 -2 v4" fill="none" stroke="'+green+'" stroke-width=".4"/>'+
      text(70,276,3,'50 mm')+'</g>';
    return xml(headings+'<g transform="translate(105 139)">'+buildPlate(s)+'</g>'+foot,'0 0 210 297','210mm','297mm');
  }
  function sample(n,phase){
    // phase is in cell pitches, increasing with clockwise rotation on the back.
    const near=Math.round(phase), residual=(phase-near)*2*Math.PI/n;
    const x=79*Math.sin(residual), radial=79*Math.cos(residual);
    return {cell:((near%n)+n)%n, angle:-360*phase/n, open:Math.abs(x)<=.75&&radial>=74&&radial<=84};
  }
  function region(n){
    const side=size(n); return [-side/2,-R-side/2,side,side].join(' ');
  }
  function aperture(n,id){
    const [x,y,width,height]=region(n).split(' ');
    return '<clipPath id="'+id+'"><rect x="'+x+'" y="'+y+'" width="'+width+'" height="'+height+'"/></clipPath>';
  }
  function exposure(s, phase, id='plate'){
    const state=sample(s.frames.length,phase);
    return state.open?'<g transform="scale(-1 1) rotate('+round(state.angle)+')"><use xlink:href="#'+id+'"/></g>':'';
  }
  function proof(s){
    validate(s);
    const n=s.frames.length, dur=n/s.fps, step=1/n;
    const times=Array.from({length:n+1},(_,i)=>round(i*step)).join(';');
    const groups=s.frames.map((_,i)=>{
      const op=Array.from({length:n+1},(_,j)=>Number(j%n===i)).join(';');
      return '<g opacity="'+Number(i===0)+'" data-sample="'+i+'">'+exposure(s,i)+'<animate attributeName="opacity" calcMode="discrete" keyTimes="'+times+'" values="'+op+'" dur="'+dur+'s" repeatCount="indefinite"/></g>';
    }).join('');
    return xml('<title>'+esc(s.title)+' — held mirror samples</title><defs>'+buildPlate(s)+aperture(n,'window')+'</defs><g clip-path="url(#window)">'+groups+'</g>',region(n),480,480);
  }
  return {inks,paper,green,outer,R,round,clamp,example,validate,art,size,buildPlate,xml,sheet,sample,region,aperture,exposure,proof,esc};
})();
if (typeof module!=='undefined'&&module.exports) module.exports=Paper;
