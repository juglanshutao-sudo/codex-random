"use strict";
// The proof uses the editor's actual renderer with the same origin and scale
// for every frame. It never mutates the active phase or observation mode.
function makeProof(scene){
  const start=scene.sequence[0],end=scene.sequence.at(-1);
  const angles=[start,(start+end)/2,end];
  const frames=angles.map(angle=>{
    const canvas=document.createElement('canvas');
    canvas.width=800;canvas.height=472;
    new PlateRenderer(canvas).draw({...scene,angle,view:'light'});
    return canvas;
  });
  const distances=scene.layers.map(layer=>
    layer.radius*(Math.sin(Optics.radians(end))-Math.sin(Optics.radians(start))));
  return {angles,frames,distances};
}
function couponSVG(layers){
  // One SVG coordinate is one millimetre. Every fabrication curve is in #arcs.
  const centers=[31,90,149],names=['远景','中景','近景'];
  const arcs=layers.map((layer,i)=>{
    const r=layer.radius/4;
    const strokes=[-4,-2,0,2,4].map(x=>{
      const anchor=[centers[i]+x,35-Math.abs(x)];
      return '<path d="'+Optics.arcPath(anchor,r)+'"/>';
    });
    return '<g id="depth-'+i+'" data-radius-mm="'+r+'">'+strokes.join('')+'</g>';
  }).join('');
  const labels=layers.map((layer,i)=>'<text x="'+centers[i]+'" y="20" text-anchor="middle">'+names[i]+' · R '+(layer.radius/4)+' mm</text>').join('');
  return '<svg xmlns="http://www.w3.org/2000/svg" width="180mm" height="64mm" viewBox="0 0 180 64">'+
    '<title>划光湖 · 三层 V 形试刻片</title><g id="arcs" fill="none" stroke="#222" stroke-width=".12">'+arcs+'</g>'+
    '<g id="print-legend" fill="#243b33" font-family="sans-serif" font-size="3"><text x="8" y="9" font-size="4.5">划光湖 · 三层 V 形试刻片</text>'+labels+
    '<path id="scale-20mm" d="M 8 52 v 2 M 8 53 h 20 M 28 52 v 2" fill="none" stroke="#222" stroke-width=".2"/>'+
    '<text x="8" y="59">20 mm</text><text x="35" y="54">按 100% 打印，先量标尺。只描 #arcs 中的 15 道弧。</text>'+
    '<text x="35" y="59">以实物记录亮点与可视角，屏幕颜色与位移为模型预测。</text></g></svg>';
}
function phaseText(angle){
  return (angle<0?'−':angle>0?'+':'')+Number(Math.abs(angle).toFixed(2))+'°';
}
function travelText(v){
  return (v<0?'−':v>0?'+':'')+Math.abs(v).toFixed(2);
}
function proofSheet(scene,proof){
  const sheet=document.createElement('canvas');sheet.width=1920;sheet.height=650;
  const g=sheet.getContext('2d'),left=42,gap=18,w=600,h=354;
  g.fillStyle='#f5f1e7';g.fillRect(0,0,sheet.width,sheet.height);
  g.fillStyle='#243b33';g.font='600 42px "Noto Serif CJK SC", serif';g.fillText(scene.title,left,68,1400);
  g.font='22px sans-serif';g.textAlign='right';g.fillText('三相光位对照 · 仅高光',1878,61);g.textAlign='left';
  ['起点','中间','终点'].forEach((label,i)=>{
    const x=left+i*(w+gap);
    g.drawImage(proof.frames[i],x,105,w,h);g.font='24px sans-serif';g.fillStyle='#243b33';
    g.fillText(label+'  '+phaseText(proof.angles[i]),x,498);
  });
  g.strokeStyle='#b7b8a5';g.beginPath();g.moveTo(left,528);g.lineTo(1878,528);g.stroke();
  g.font='22px sans-serif';g.fillText('起点至终点的水平位移',left,573);
  proof.distances.forEach((v,i)=>g.fillText(['远景','中景','近景'][i]+'   '+travelText(v)+' u',390+i*380,573));
  g.fillStyle='#526458';g.font='18px sans-serif';g.fillText('1 u 对应刻稿 0.25 mm。此图为屏幕模型光位样张；实体亮度、清晰度和可视角需以试刻片观察。',left,616);
  return sheet;
}
